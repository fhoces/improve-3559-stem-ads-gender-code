"""Made-up campaign reports shaped like a Facebook Ads Manager export (lifetime totals, age and gender
breakdown), one campaign per country. NOT the authors' data. Writes the report and truth.json.
usage: python3 test/make_fake.py <out folder> [--daily] [--seed N]"""
import argparse
import json
import os

import numpy as np
import pandas as pd

AGES = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
# planted effects on reach (persons), by age group, for women relative to men
FEMALE_REACH = {"18-24": -250, "25-34": -300, "35-44": -150, "45-54": -100, "55-64": 10, "65+": 0}
AGE_REACH = {"18-24": 1000, "25-34": 700, "35-44": 300, "45-54": 150, "55-64": 20, "65+": 0}


def make(seed=1, n_countries=191, daily=False):
    rng = np.random.default_rng(seed)
    base = np.round(rng.lognormal(mean=5.2, sigma=1.1, size=n_countries))
    names = [f"Country {i:03d}" for i in range(1, n_countries + 1)]
    rows = []
    for k, name in enumerate(names):
        start = pd.Timestamp("2016-03-01") + pd.Timedelta(days=int(rng.integers(0, 10)))
        days = int(rng.integers(7, 22))
        for a in AGES:
            for g in ["female", "male"]:
                mu = base[k] + AGE_REACH[a] + (FEMALE_REACH[a] if g == "female" else 0)
                reach = max(0, int(round(mu + rng.normal(0, 0.3 * base[k] + 50))))
                reach = min(reach, 13400)
                freq = (3.2 if g == "female" else 2.6) + rng.gamma(0.7, 2.0)
                impr = int(round(reach * freq)) if reach > 0 else 0
                impr = min(impr, 24980)
                p = 0.0017 if g == "female" else 0.0014
                clicks = int(rng.binomial(impr, p))
                uclicks = clicks - int(rng.binomial(clicks, 0.07))
                rows.append([start, start + pd.Timedelta(days=days), f"STEM careers - {name}", a, g,
                             reach, impr, clicks, uclicks])
        if rng.random() < 0.6:  # Facebook's unknown-gender group, small
            for a in AGES[:3]:
                r = int(rng.integers(0, 40))
                i = int(r * 4)
                rows.append([start, start + pd.Timedelta(days=days), f"STEM careers - {name}", a, "unknown",
                             r, i, int(rng.binomial(i, 0.0015)), 0])
    df = pd.DataFrame(rows, columns=["Reporting Starts", "Reporting Ends", "Campaign Name", "Age", "Gender",
                                     "Reach", "Impressions", "Clicks (All)", "Unique Clicks (All)"])
    # one country x group cell absent from the export (2291 of 2292)
    drop = df[(df["Gender"] == "female") & (df["Age"] == "65+")].index[int(rng.integers(0, n_countries))]
    df = df.drop(index=drop)
    df["Frequency"] = (df["Impressions"] / df["Reach"].where(df["Reach"] > 0)).round(6)
    df["Amount Spent (USD)"] = (df["Clicks (All)"] * rng.uniform(0.03, 0.2, len(df))).round(2)
    df["CPC (All) (USD)"] = (df["Amount Spent (USD)"] / df["Clicks (All)"].where(df["Clicks (All)"] > 0)).round(6)
    df = df[["Reporting Starts", "Reporting Ends", "Campaign Name", "Age", "Gender", "Reach", "Impressions",
             "Frequency", "Clicks (All)", "Unique Clicks (All)", "CPC (All) (USD)", "Amount Spent (USD)"]]
    truth = {"seed": seed, "countries": n_countries,
             "cells_male_female": int(df["Gender"].isin(["male", "female"]).sum()),
             "planted_female_reach": FEMALE_REACH,
             "planted_female_reach_mean": float(np.mean(list(FEMALE_REACH.values())))}
    if daily:
        out = []
        for _, r in df.iterrows():
            nd = 3
            wi = rng.dirichlet(np.ones(nd))
            imp = np.floor(wi * r["Impressions"]).astype(int)
            imp[0] += r["Impressions"] - imp.sum()
            rch = np.minimum(np.ceil(wi * r["Reach"] * 1.3).astype(int), imp)  # daily reach overlaps across days
            clk = np.floor(wi * r["Clicks (All)"]).astype(int)
            clk[0] += r["Clicks (All)"] - clk.sum()
            for d in range(nd):
                rr = r.copy()
                rr["Reporting Starts"] = rr["Reporting Ends"] = r["Reporting Starts"] + pd.Timedelta(days=d)
                rr["Impressions"], rr["Reach"], rr["Clicks (All)"] = imp[d], rch[d], clk[d]
                rr["Unique Clicks (All)"] = min(r["Unique Clicks (All)"], clk[d])
                out.append(rr)
        df = pd.DataFrame(out)
    return df, truth


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    df, truth = make(a.seed, daily=a.daily)
    df["Reporting Starts"] = pd.to_datetime(df["Reporting Starts"]).dt.strftime("%Y-%m-%d")
    df["Reporting Ends"] = pd.to_datetime(df["Reporting Ends"]).dt.strftime("%Y-%m-%d")
    df.to_csv(os.path.join(a.out, "campaign_report.csv"), index=False)
    with open(os.path.join(a.out, "truth.json"), "w") as f:
        json.dump(truth, f, indent=1)
    print(len(df), "rows written")
