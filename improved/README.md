# Code for Tables 2 and 3, written from the paper

The study is "Algorithmic Bias? An Empirical Study of Apparent Gender-Based Discrimination in the Display of STEM Career Ads" (Lambrecht and
Tucker, Management Science, 2019). The code goes from a campaign report in the shape of a Facebook Ads Manager export to the totals of Table 2,
the "more men than women" figure and the six columns of Table 3. **It has never been run on the authors' data. It has no result.** What was done
and checked: [the report](../IMPROVEMENT-REPORT.md).

## The chain
1. `code/pipeline.py`, `cells`: takes the country from the campaign name, keeps men and women, and makes one row per country, age group and
   gender. Several rows for one cell (daily rows) stop the run, because reach cannot be added across days.
2. `table2` and `gap`: totals by age group and gender, click rates, and the men over women figure on impressions and on reach.
3. `table3`: Equation 1 by ordinary least squares with age effects, Female by age interactions and country effects, robust (HC1) errors.
4. `code/run_all.py`: runs all and writes `cells.csv`, `table2.csv`, `headline.json` and `table3.csv`.

`code/settings.json` holds every setting; `out/choices.tsv` gives each one its place in the paper.

## How to run it on the campaign reports

    python3 code/run_all.py <folder with campaign_report.csv> [<output folder>]

## The tests, on made-up files

    python3 test/run_tests.py test/work out/checks.txt

The made-up reports are written into `test/work/` and are not kept in the repository. Their countries and numbers are invented and say nothing
about the study.
