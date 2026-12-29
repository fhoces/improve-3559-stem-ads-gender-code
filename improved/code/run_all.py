"""Run all steps: python3 code/run_all.py <inputs folder> [<out folder>]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline as P  # noqa: E402


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: python3 code/run_all.py <inputs folder> [<out folder>]")
    here = os.path.dirname(os.path.abspath(__file__))
    s = P.load_settings(os.path.join(here, "settings.json"))
    inp = os.path.join(sys.argv[1], s["input_file"])
    if not os.path.exists(inp):
        sys.exit(f"STOP: input missing: {inp} (the authors' campaign report is private; "
                 "see inputs/SOURCES.tsv, or make a made-up one with test/make_fake.py)")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(here), "out")
    os.makedirs(out, exist_ok=True)
    c = P.cells(P.read_report(inp), s)
    c.to_csv(os.path.join(out, "cells.csv"), index=False)
    P.table2(c, s).to_csv(os.path.join(out, "table2.csv"))
    g = P.gap(c, s)
    gr = P.gap(c, {**s, "measure_for_gap": "reach"})
    with open(os.path.join(out, "headline.json"), "w") as f:
        json.dump({"cells": len(c), "countries": int(c["country"].nunique()), "gap": g, "gap_on_reach": gr}, f, indent=1)
    t3 = P.table3(c, s)
    t3.to_csv(os.path.join(out, "table3.csv"), index=False, float_format="%.6g")
    print(f"cells {len(c)}, countries {c['country'].nunique()}")
    print(f"men over women on {g['measure']}: {g['men_over_women']:.4f}; women below men: {g['women_below_men']:.4f}")
    print(f"men over women on reach: {gr['men_over_women']:.4f}")
    print(t3[t3.term == "Female"][["column", "outcome", "coef", "se", "n"]].to_string(index=False))


if __name__ == "__main__":
    main()
