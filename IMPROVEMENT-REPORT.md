# Improvement report: STEM career ads shown to fewer women

| | |
|---|---|
| Study | Algorithmic Bias? An Empirical Study of Apparent Gender-Based Discrimination in the Display of STEM Career Ads |
| Authors | Anja Lambrecht and Catherine Tucker, 2019 |
| Version used | The authors' version of 9 March 2018 (LBS Research Online, https://lbsresearch.london.edu/id/eprint/967/); the journal version (Management Science 65(7), 2966-2981, https://doi.org/10.1287/mnsc.2018.3093) has the same Tables 2 and 3 |
| Census score before | 3 of 7: method described in detail; no code or data published |
| Census score after | 4 of 7: code from the paper for Table 2 and Equation 1 (Table 3), tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 28 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 3.95 dollars at API list prices: 1.68 for the searches, the code and its checks and 2.27 for the second check and this repository |

## 1. Summary
The paper reports that an ad for careers in science and technology, run on Facebook in 191 countries, was shown to over 20 percent more men than women, but it published no code or data. This repository adds code, written from the paper, that goes from the campaign reports the authors describe (by country, age group and gender) to the totals of Table 2, the "more men than women" figure and the regressions of Equation 1 in Table 3. The code was tested on made-up files only; it was never run on the authors' data, which are not public.

## 2. What the authors published
The paper and its accepted manuscript. No code, data or supplement was found. Places searched on 28 December 2026: GitHub repositories (nothing); DataCite, which covers Zenodo, Dryad, Harvard Dataverse, openICPSR and figshare (nothing); the Zenodo search (nothing); the MIT DSpace record of the paper (the paper only); a web search (no data or code). The journal's supplement page refused the script and is listed for a check in a browser; Harvard Dataverse refused and openICPSR gave a server error, both covered by the DataCite search. Earlier searches at scoring time (December 2026) found nothing either.

## 3. What was improved
Code for the chain of the main number (folder `code/`). It reads a campaign report in the shape of a Facebook Ads Manager export (lifetime totals by campaign, age group and gender), takes the country from the campaign name (one campaign per country, p. 10 of the paper), keeps men and women, and builds one row per country, age group and gender, as in Table 1. From these rows it computes the totals of Table 2 (impressions, clicks, click rates by age and gender), the ratio of men's to women's impressions (the "over 20 percent" of p. 3), the same on reach, and Equation 1 by ordinary least squares with age effects, the female and age interactions, country effects and robust standard errors, for the six columns of Table 3. Every choice the paper leaves open is a named switch in `code/settings.json`.

A generator of made-up campaign reports (folder `test/`) with the column names, blanks and sizes of such an export, 191 made-up countries, a small unknown-gender group and one country-group cell absent, as the 2291 observations of Table 3 suggest. The generator plants known effects of gender on reach.

## 4. How it was checked
On two made-up files: the number of rows kept (2291) and of countries (191); the Table 2 totals against sums computed separately from the raw file; the ratio against a separate computation; the Female coefficient, standard error and N of Table 3 columns 1 to 4 against a separate least-squares computation written without the main code (agree to within one part in a million); the planted effects recovered within their sampling error. All passed. On values the paper prints: the ratio step applied to the printed Table 2 totals gives 27.6 percent more impressions for men (and 21.6 percent fewer for women), both over 20 percent as the text says. Seven planted errors were each caught: unknown gender counted as women, one country dropped, a mean in place of a sum, gender lost in the grouping, the Female indicator flipped, the country replaced by the campaign start date, and reach summed over daily rows. A run from a clean copy gave the same outputs. A second check by a new agent wrote its own version of the cell step, the ratio and Table 3 columns 1, 3 and 5 from the paper and the note of choices written before any run, before reading this code, and ran it on the same made-up file: every number agreed (column 1 Female -210.33, standard error 59.34; column 3 -134.71, 8.26; impressions ratio 9.05 percent on the made-up file). It planted two further errors, a wrong age-group merge (55-64 counted as 65+) and country fixed effects left out; both were caught, and both are now among the planted errors of the tests (nine in all). On a nearly balanced file, leaving out the country effects moves the Female coefficient by only 0.2 percent; the check catches it through the standard error and the exact comparison with the separate computation.

## 5. What it does not do
It does not reproduce any number of the paper from the authors' data: those data are private and made-up data never count. It does not cover the click models of Table 4, the World Bank analysis of Table 5, the bid data of Table 7, the retailer data or the tests on other platforms (Tables 8 to 10). It does not say whether the paper's 20 percent is on impressions or on reach; it reports both.

## 6. Choices the paper does not state
Measure behind "over 20 percent": impressions, from Table 2 (reach reported beside it). Base of the ratio: men over women minus one (women below men reported beside it). Unknown gender: dropped. A country-group cell absent from the report: left out, which gives 2291 rows (switch to fill a zero row). Robust standard errors: HC1. Several rows for one country and group (daily rows): the code stops, because reach cannot be added across days. Frequency where reach is zero: missing. The switch `reach_zero_cells` drops such cells from the frequency columns only (default) or from all six columns (one sample). The paper prints 2291 observations in all six columns. One reading settles this: Table 1 is not on the 2291 cells of Table 3. The Table 2 totals (4,515,713 impressions, 7,077 clicks) divided by the Table 1 means (1911.8 and 3.00) give about 2,360 rows, about 70 more than Table 3. Its minima of 0 can then come from rows outside Table 3, and the 2291 cells of Table 3 all have reach above 0. Under that reading both settings give the same result on the authors' data. All are in `out/choices.tsv` with the page of the paper.

## 7. How to get the data
The campaign reports belong to the authors (and the platform). They are not public and the paper gives no terms of access. Nothing was obtained. Anyone holding them sets `country_pattern` in `code/settings.json` to the authors' campaign names and runs the command below. The repository holds no data; the made-up files are made by the generator.

## 8. How to run it
Python 3.11 with pandas 2.2, numpy 1.26 and statsmodels 0.14. From the folder `improved/`:
`python3 code/run_all.py <folder with campaign_report.csv> [<out folder>]` runs the chain.
`python3 test/make_fake.py test/fake` writes a made-up report; `python3 test/run_tests.py test/work out/checks.txt` runs every check and planted error.

## 9. Files
Nothing of the authors is included; the paper is at the addresses above. `IMPROVEMENT-REPORT.md`: this report. `improved/code/`: `pipeline.py` (the steps), `run_all.py` (one command), `settings.json` (switches with their places in the paper). `improved/test/`: `make_fake.py` (made-up reports), `run_tests.py` (checks and planted errors; the printed Table 2 is typed here only, for the test of the ratio step). `improved/out/`: `checks.txt` (every check and planted error) and `choices.tsv` (every choice with its place in the paper). `improved/inputs/SOURCES.tsv`: the inputs and where they are held. The made-up files are not stored; `make_fake.py` writes them again (seed 1 gives the same file byte for byte).
