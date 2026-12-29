"""Checks of our code on made-up files, plus planted errors that must fail.
usage: python3 test/run_tests.py <work folder for made-up files> <out file>"""
import types
import csv
import json
import os
import subprocess
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "code"))
sys.path.insert(0, HERE)
import pipeline as P  # noqa: E402
import make_fake  # noqa: E402

S = P.load_settings(os.path.join(ROOT, "code", "settings.json"))
AGES = S["age_groups"]

# Printed Table 2 of the paper (p. 13), typed here for the test of the ratio step only.
TABLE2_PRINTED = {  # age: (male impressions, female impressions, male clicks, female clicks)
    "18-24": (746719, 649590, 1156, 1171), "25-34": (662996, 495996, 873, 758),
    "35-44": (412457, 283596, 501, 480), "45-54": (307701, 224809, 413, 414),
    "55-64": (209608, 176454, 320, 363), "65+": (192317, 153470, 307, 321)}


# ---- independent versions, written without the pipeline (plain csv and numpy) ----
def indep_cells(path):
    acc = defaultdict(lambda: [0, 0, 0])
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["Gender"] not in ("male", "female"):
                continue
            k = (r["Campaign Name"].split(" - ", 1)[1], r["Age"], r["Gender"])
            acc[k][0] += int(r["Impressions"])
            acc[k][1] += int(r["Reach"])
            acc[k][2] += int(r["Clicks (All)"])
    return acc


def indep_ols(acc, y_index, interactions):
    keys = sorted(acc)
    countries = sorted({k[0] for k in keys})
    ages = [a for a in AGES if a != "65+"]
    X, y = [], []
    for c, a, g in keys:
        fem = 1.0 if g == "female" else 0.0
        row = [fem] + [1.0 if a == x else 0.0 for x in ages]
        if interactions:
            row += [fem * (1.0 if a == x else 0.0) for x in ages]
        row += [1.0 if c == x else 0.0 for x in countries]  # all country dummies, no constant
        X.append(row)
        y.append(acc[(c, a, g)][y_index])
    X, y = np.array(X), np.array(y, float)
    n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ y
    e = y - X @ b
    V = XtXi @ (X.T * e ** 2) @ X @ XtXi * n / (n - k)  # HC1
    return b[0], np.sqrt(V[0, 0]), n


# ---- the checks ----
def run_checks(P, path, truth):
    res = []

    def chk(name, ours, ref, ok):
        res.append((name, ours, ref, bool(ok)))

    rep = P.read_report(path)
    c = P.cells(rep, S)
    acc = indep_cells(path)
    chk("cells kept (male and female rows)", len(c), truth["cells_male_female"], len(c) == truth["cells_male_female"])
    chk("countries", c["country"].nunique(), truth["countries"], c["country"].nunique() == truth["countries"])
    t2 = P.table2(c, S)
    for g in ["male", "female"]:
        for a in AGES:
            ref = sum(v[0] for k, v in acc.items() if k[1] == a and k[2] == g)
            chk(f"table2 {g} impressions {a}", t2.loc[a, f"{g}_impressions"], ref, t2.loc[a, f"{g}_impressions"] == ref)
    gp = P.gap(c, S)
    men = sum(v[0] for k, v in acc.items() if k[2] == "male")
    wom = sum(v[0] for k, v in acc.items() if k[2] == "female")
    chk("gap men over women, impressions", gp["headline"], men / wom - 1, abs(gp["headline"] - (men / wom - 1)) < 1e-12)
    t3 = P.table3(c, S)
    for col, yi, inter in [(1, 0, False), (2, 0, True), (3, 1, False), (4, 1, True)]:
        b, se, n = indep_ols(acc, yi, inter)
        r = t3[(t3.column == col) & (t3.term == "Female")].iloc[0]
        chk(f"table3 col {col} Female coef", r.coef, b, abs(r.coef - b) <= 1e-6 * max(1, abs(b)))
        chk(f"table3 col {col} Female se", r.se, se, abs(r.se - se) <= 1e-6 * max(1, se))
        chk(f"table3 col {col} N", r.n, n, r.n == n)
    r3 = t3[(t3.column == 3) & (t3.term == "Female")].iloc[0]
    tr = truth["planted_female_reach_mean"]
    chk("col 3 Female recovers the planted mean effect (3 se)", r3.coef, tr, abs(r3.coef - tr) < 3 * r3.se)
    r4 = t3[(t3.column == 4) & (t3.term.str.startswith("Female x"))].set_index("term")
    for a in AGES[:-1]:
        plant = truth["planted_female_reach"][a] - truth["planted_female_reach"]["65+"]
        got = r4.loc["Female x Age" + a, "coef"]
        se = r4.loc["Female x Age" + a, "se"]
        chk(f"col 4 Female x {a} recovers planted (4 se)", got, plant, abs(got - plant) < 4 * se)
    return res


def printed_ratio_check(P):
    """The ratio step run on the printed Table 2 totals (p. 13): must exceed 0.20 ('over 20%')."""
    rows = []
    for a, (mi, fi, mc, fc) in TABLE2_PRINTED.items():
        rows.append({"country": "all", "age": a, "gender": "male", "impressions": mi, "clicks": mc, "reach": 0})
        rows.append({"country": "all", "age": a, "gender": "female", "impressions": fi, "clicks": fc, "reach": 0})
    c = pd.DataFrame(rows)
    g = P.gap(c, S)
    return [("printed Table 2: men over women > 0.20", round(g["men_over_women"], 4), "over 0.20", g["men_over_women"] > 0.20),
            ("printed Table 2: women below men > 0.20", round(g["women_below_men"], 4), "over 0.20", g["women_below_men"] > 0.20)]


# ---- planted errors: each must make at least one check fail ----
def mutants():
    m = {}
    orig_cells, orig_table2, orig_gap = P.cells, P.table2, P.gap

    def unknown_as_women(df, s):
        df = df.copy()
        df["gender"] = df["gender"].str.lower().replace({"unknown": "female"})
        return orig_cells(df, {**s, "reach_over_days": "sum"})
    m["unknown gender counted as women"] = {"cells": unknown_as_women}

    def drop_country(df, s):
        c = orig_cells(df, s)
        return c[c["country"] != sorted(c["country"].unique())[0]]
    m["one country dropped"] = {"cells": drop_country}

    def mean_totals(c, s):
        t = orig_table2(c, s)
        for g in ["male", "female"]:
            t[f"{g}_impressions"] = c[c.gender == g].groupby("age")["impressions"].mean().reindex(s["age_groups"])
        return t
    m["mean instead of sum in Table 2"] = {"table2": mean_totals}

    def gap_age_only(c, s):
        r = orig_gap(c, s)
        x = c.groupby("age")[s["measure_for_gap"]].sum()
        r["headline"] = float(x.max() / x.min() - 1)
        return r
    m["gap grouped by age, gender lost"] = {"gap": gap_age_only}

    def flip_female(df, s):
        c = orig_cells(df, s)
        c["female"] = 1 - c["female"]
        return c
    m["Female indicator flipped"] = {"cells": flip_female}

    def key_by_start(df, s):
        df = df.copy()
        df["campaign"] = "STEM careers - " + df["start"].astype(str)
        return orig_cells(df, {**s, "reach_over_days": "sum"})
    m["country key replaced by campaign start date"] = {"cells": key_by_start}

    def merge_55_into_65(df, s):  # added at the second check: a wrong age-group merge after the cell sums
        c = orig_cells(df, s)
        c.loc[c["age"] == "55-64", "age"] = "65+"
        return c
    m["age group 55-64 merged into 65+"] = {"cells": merge_55_into_65}

    def no_country_effects(df, s):  # added at the second check: country fixed effects left out
        c = orig_cells(df, s)
        c["country"] = "all"
        return c
    m["country fixed effects left out"] = {"cells": no_country_effects}
    return m


def main():
    work = sys.argv[1]
    outf = sys.argv[2]
    lines = []
    allok = True
    for seed in (1, 2):
        d = os.path.join(work, f"seed{seed}")
        os.makedirs(d, exist_ok=True)
        df, truth = make_fake.make(seed)
        df.to_csv(os.path.join(d, "campaign_report.csv"), index=False)
        res = run_checks(P, os.path.join(d, "campaign_report.csv"), truth)
        for name, a, b, ok in res:
            lines.append(f"seed {seed}\t{name}\tours {a}\treference {b}\t{'passed' if ok else 'FAILED'}")
            allok &= ok
    for name, a, b, ok in printed_ratio_check(P):
        lines.append(f"printed\t{name}\tours {a}\treference {b}\t{'passed' if ok else 'FAILED'}")
        allok &= ok
    # daily rows: the default must stop, and summing reach over days must break the totals of reach
    d = os.path.join(work, "daily")
    os.makedirs(d, exist_ok=True)
    df, truth = make_fake.make(1, daily=True)
    df.to_csv(os.path.join(d, "campaign_report.csv"), index=False)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "code", "run_all.py"), d, os.path.join(d, "out")],
                       capture_output=True, text=True)
    stopped = r.returncode != 0 and "reach cannot be summed" in (r.stderr + r.stdout)
    lines.append(f"daily\tdaily rows stop the default run\tours {'stopped' if stopped else 'ran'}\treference stopped\t{'passed' if stopped else 'FAILED'}")
    allok &= stopped
    lifetime, _ = make_fake.make(1)
    lr = lifetime[lifetime.Gender.isin(["male", "female"])]["Reach"].sum()
    cd = P.cells(P.read_report(os.path.join(d, "campaign_report.csv")), {**S, "reach_over_days": "sum"})
    caught = cd["reach"].sum() != lr
    lines.append(f"planted\treach summed over daily rows\tours {int(cd['reach'].sum())}\tlifetime {int(lr)}\t{'caught' if caught else 'NOT CAUGHT'}")
    allok &= caught
    # planted errors in the code
    path = os.path.join(work, "seed1", "campaign_report.csv")
    _, truth = make_fake.make(1)
    for name, patch in mutants().items():
        Q = types.SimpleNamespace(**{k: getattr(P, k) for k in dir(P) if not k.startswith('__')})
        for fn, f in patch.items():
            setattr(Q, fn, f)
        try:
            res = run_checks(Q, path, truth)
            failed = [x[0] for x in res if not x[3]]
        except SystemExit as e:
            failed = [f"stopped: {e}"]
        caught = len(failed) > 0
        lines.append(f"planted\t{name}\t{len(failed)} checks failed\tfirst: {failed[0] if failed else '-'}\t{'caught' if caught else 'NOT CAUGHT'}")
        allok &= caught
    # switch reach_zero_cells: one sample (cells with reach above 0) in all six columns
    c1 = P.cells(P.read_report(os.path.join(work, "seed1", "campaign_report.csv")), S)
    t3a = P.table3(c1, {**S, "reach_zero_cells": "all_columns"})
    ns = sorted(set(t3a.loc[t3a.term == "Female", "n"]))
    want = int((c1["reach"] > 0).sum())
    ok = ns == [want]
    lines.append(f"switch\treach_zero_cells all_columns: one N in all six columns\tours {ns}\treference [{want}]\t{'passed' if ok else 'FAILED'}")
    allok &= ok
    lines.append(f"ALL\t{'passed' if allok else 'FAILED'}")
    with open(outf, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(l for l in lines if "seed 2" not in l and "table2" not in l))
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
