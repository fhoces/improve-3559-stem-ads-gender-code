# Improvement of "Algorithmic Bias? An Empirical Study of Apparent Gender-Based Discrimination in the Display of STEM Career Ads" (Lambrecht and Tucker)

Management Science 65(7), 2966-2981, 2019. The version used is the authors' version of 9 March 2018.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that goes from a Facebook campaign report by country, age group and gender to the totals of Table 2, the "more men than
women" figure and the six regressions of Table 3. **It holds code and no result.** The campaign reports belong to the authors, so the code has
been run only on made-up files, and no result was compared with the paper. **It has never run on the authors' data.**
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1287/mnsc.2018.3093 (journal version); the authors' version is at https://lbsresearch.london.edu/id/eprint/967/.
  No code and no data of the authors were found for it. Section 2 of the report lists the places searched.
- **The campaign reports** (one Facebook campaign for each of 191 countries, with impressions, reach, clicks and unique clicks by age group and
  gender): held by the authors and the platform. They are not public, and the paper gives no terms of access.

## Running

Python 3 with numpy, pandas and statsmodels. From `improved/`:

    python3 test/make_fake.py test/fake                  # a made-up report (seed 1)
    python3 code/run_all.py test/fake test/fake_out      # the chain on it
    python3 test/run_tests.py test/work out/checks.txt   # every check and nine planted errors, under a minute

A holder of the campaign reports runs `python3 code/run_all.py <folder with campaign_report.csv>` after setting `country_pattern` in
`code/settings.json` to the campaign names. See `improved/README.md`.
