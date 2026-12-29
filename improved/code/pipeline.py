"""Steps from a Facebook campaign report (country x age x gender) to Table 2 and Table 3 of
Lambrecht and Tucker (2019). Our code, written from the paper; never run on the authors' data."""
import json
import re
import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

COLS = {"Campaign Name": "campaign", "Age": "age", "Gender": "gender", "Reach": "reach",
        "Impressions": "impressions", "Frequency": "frequency", "Clicks (All)": "clicks",
        "Unique Clicks (All)": "unique_clicks", "Reporting Starts": "start"}
COUNTS = ["impressions", "reach", "clicks", "unique_clicks"]


def load_settings(path):
    with open(path) as f:
        return json.load(f)


def read_report(path):
    df = pd.read_csv(path)
    missing = [c for c in COLS if c not in df.columns]
    if missing:
        sys.exit(f"STOP: the report lacks the columns {missing}")
    return df.rename(columns=COLS)


def country_of(df, s):
    pat = re.compile(s["country_pattern"])
    m = df["campaign"].map(lambda x: pat.match(str(x)))
    if m.isna().any():
        bad = df.loc[m.isna(), "campaign"].unique()[:5]
        sys.exit(f"STOP: campaign names that do not give a country: {list(bad)}")
    return m.map(lambda x: x.group(1))


def cells(df, s):
    """One row per country x age group x gender, as in Table 1 and Table 3."""
    df = df.copy()
    df["country"] = country_of(df, s)
    df["gender"] = df["gender"].str.lower()
    if s["unknown_gender"] == "drop":
        df = df[df["gender"].isin(["male", "female"])]
    else:
        sys.exit("STOP: unknown_gender must be 'drop'")
    bad_age = set(df["age"]) - set(s["age_groups"])
    if bad_age:
        sys.exit(f"STOP: age groups not in settings: {sorted(bad_age)}")
    for c in COUNTS:
        df[c] = pd.to_numeric(df[c]).fillna(0)
    key = ["country", "age", "gender"]
    if df.duplicated(key).any() and s["reach_over_days"] != "sum":
        sys.exit("STOP: several rows for one country x age x gender (daily rows?); reach cannot be summed over days. "
                 "Export lifetime totals, or set reach_over_days to 'sum' knowingly.")
    out = df.groupby(key, as_index=False)[COUNTS].sum()
    if s["fill_missing_cells"]:
        full = pd.MultiIndex.from_product([sorted(out["country"].unique()), s["age_groups"], ["male", "female"]],
                                          names=key).to_frame(index=False)
        out = full.merge(out, on=key, how="left").fillna({c: 0 for c in COUNTS})
    out["frequency"] = np.where(out["reach"] > 0, out["impressions"] / out["reach"].where(out["reach"] > 0), np.nan)
    out["female"] = (out["gender"] == "female").astype(int)
    return out


def table2(c, s):
    """Totals by age group and gender across all countries, and the click rates."""
    t = c.pivot_table(index="age", columns="gender", values=["impressions", "clicks", "reach"], aggfunc="sum")
    t = t.reindex(s["age_groups"])
    t.columns = [f"{g}_{v}" for v, g in t.columns]
    for g in ["male", "female"]:
        t[f"{g}_clickrate"] = t[f"{g}_clicks"] / t[f"{g}_impressions"]
    return t


def gap(c, s):
    """The 'more men than women' figure on the chosen measure and base."""
    m = s["measure_for_gap"]
    men = c.loc[c["gender"] == "male", m].sum()
    women = c.loc[c["gender"] == "female", m].sum()
    res = {"measure": m, "men": float(men), "women": float(women),
           "men_over_women": float(men / women - 1), "women_below_men": float(1 - women / men)}
    res["headline"] = res[s["gap_base"]]
    return res


def table3(c, s):
    """Equation 1: OLS of the outcome on Female, age effects, Female x age, country effects; robust SEs."""
    d = c.copy()
    ages = [a for a in s["age_groups"] if a != s["omitted_age"]]
    names = {}
    for a in ages:
        v = "age_" + a.replace("-", "_")
        d[v] = (d["age"] == a).astype(int)
        d["fem_x_" + v] = d[v] * d["female"]
        names[v] = "Age" + a
        names["fem_x_" + v] = "Female x Age" + a
    names["female"] = "Female"
    agev = " + ".join("age_" + a.replace("-", "_") for a in ages)
    inter = " + ".join("fem_x_age_" + a.replace("-", "_") for a in ages)
    if s.get("reach_zero_cells", "frequency_columns_only") == "all_columns":
        d = d[d["reach"] > 0]
    elif s.get("reach_zero_cells", "frequency_columns_only") != "frequency_columns_only":
        sys.exit("STOP: reach_zero_cells must be 'frequency_columns_only' or 'all_columns'")
    rows = []
    for col, (y, full) in enumerate([("impressions", False), ("impressions", True), ("reach", False),
                                     ("reach", True), ("frequency", False), ("frequency", True)], start=1):
        f = f"{y} ~ female + {agev}" + (f" + {inter}" if full else "") + " + C(country)"
        dd = d.dropna(subset=[y])
        fit = smf.ols(f, data=dd).fit(cov_type=s["robust_se"])
        for v, lab in names.items():
            if v in fit.params.index:
                rows.append({"column": col, "outcome": y, "term": lab, "coef": fit.params[v], "se": fit.bse[v],
                             "n": int(fit.nobs), "r2": fit.rsquared})
    return pd.DataFrame(rows)
