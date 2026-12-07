# Clinical Trial Survival Analysis

**Which clinical trials are terminated early, and can we predict it from what is known at the start?**

I analysed more than 264,000 interventional trials registered on ClinicalTrials.gov (2008 to 2026) with survival analysis, and tested the model on trials it had never seen.

## Key findings

- **Industry-sponsored trials are terminated about twice as often.** Within 3 years, 9.4% of industry-sponsored trials were terminated, against 4.6% for trials with other sponsors.
- **Sponsor type is the strongest factor.** After adjusting for trial design, industry sponsorship has a hazard ratio of about 1.5 to 1.8 compared with federal sponsors (1.76 in the main model, 95% CI 1.60 to 1.94; 1.53 when number of countries and sites are left out). NIH-sponsored trials have about half the termination hazard (HR 0.54).
- **Purpose matters too.** Diagnostic, supportive-care and device-feasibility trials are terminated more often than basic-science trials, while prevention and health-services research trials are terminated less often.
- **Predictions hold up on newer trials.** The model ranks trials by termination risk with a C-index of 0.64 on training trials and 0.63 on trials that started in 2019 to 2021 (0.62 on both if number of countries and sites are left out).
- **Ignoring completion overstates risk.** Because completed trials can no longer be terminated, a standard Kaplan-Meier analysis overstates termination. Industry trials: 15.2% by the naive method, 9.4% when completion is treated as a competing outcome.

![Cumulative incidence of termination and completion by sponsor](reports/figures/cif_sponsor.png)

![Hazard ratios](reports/figures/forest_plot.png)

## Approach

1. **Data.** Built from the AACT database (the PostgreSQL version of ClinicalTrials.gov) with `src/data_pipeline/extract_cohort.sql`. The cohort is interventional studies with an actual start date from 2008 onwards.
2. **Time-based split.** Trials starting before 2019 train the models, and trials starting in 2019 or later test them, like predicting the future from the past.
3. **Features known at the start of a trial.** Phase, sponsor type, masking, allocation, intervention model, primary purpose, number of arms, oncology flag, number of countries and number of sites. Enrollment was excluded on purpose because for finished trials it reflects how the trial ended (leakage).
4. **Models.** A Cox proportional hazards model for prediction, and a phase-stratified Cox model to read effects without assuming phase effects are constant over time.
5. **Evaluation.** Concordance index on the test period, and calibration (predicted against observed risk in five risk groups at 12, 24 and 36 months).
6. **Competing risks.** Aalen-Johansen cumulative incidence of termination and completion.

Details are in [`docs/methodology.md`](docs/methodology.md).

## Results at a glance

| Measure | Value |
|---|---|
| Trials analysed | 264,559 |
| C-index, training (start before 2019) | 0.64 |
| C-index, test (start 2019 to 2021) | 0.63 |
| Industry vs federal sponsor, hazard ratio | 1.76 (1.60 to 1.94); 1.53 without countries and sites |
| NIH vs federal sponsor, hazard ratio | 0.54 |
| 3-year termination, industry (competing risks) | 9.4% |
| 3-year termination, other sponsors (competing risks) | 4.6% |

## Robustness check

Number of countries and number of sites come from a registry snapshot taken after the trials ran, so they may partly reflect the outcome. I refitted the models without them:

| | With both features | Without |
|---|---|---|
| C-index, train | 0.637 | 0.626 |
| C-index, test (2019 to 2021 starts) | 0.634 | 0.623 |
| Industry hazard ratio, standard Cox | 1.78 | 1.54 |
| Industry hazard ratio, phase-stratified Cox | 1.76 | 1.53 |

Predictive ranking barely changes, so those two features are not driving the results. The industry hazard ratio is positive and large either way, but its size depends on them, so it is best read as roughly 1.5 to 1.8.

## Limitations

- Trials that started recently are mostly still running, so results for them are less certain.
- The model underestimates termination in the highest-risk group (about 21% observed against 16% predicted at 3 years). Many causes of termination, such as slow recruitment or funding, are not in the data, so discrimination is moderate.
- Number of countries and sites come from a registry snapshot taken after the trials ran, so they may partly reflect the outcome. Enrollment was excluded for the same reason.
- Proportional hazards is violated for some variables. Phase is stratified, but other effects are averages over time.
- Results are associations, not causes. Industry sponsorship being linked to termination does not mean it causes it.

## Repository structure

```
src/data_pipeline/   SQL extraction and dataset build
notebooks/           01 EDA, 02 model preparation, 03 evaluation and results
docs/                data dictionary, metadata, methodology
reports/             figures and hazard ratio table
models/              saved fitted models (regenerated by notebook 03)
requirements.txt     package versions
```

## How to reproduce

1. Create an environment and install the packages:
   ```bash
   python -m venv .venv
   pip install -r requirements.txt
   ```
2. Create a free account at [AACT](https://aact.ctti-clinicaltrials.org/) and set your credentials as environment variables (never put them in code):
   ```bash
   export AACT_USER=your_username
   export AACT_PASSWORD=your_password
   ```
3. Check the extract, then build the dataset:
   ```bash
   python src/data_pipeline/build_dataset.py --check   # prints value counts, writes nothing
   python src/data_pipeline/build_dataset.py           # writes raw_trials.csv and trials_survival.csv
   ```
4. Put `trials_survival.csv` in `data/processed/`, then run the notebooks in order: `01_eda`, `02_Survival_Model_Preparation`, `03_Model_Evaluation`.

The data itself is not included in the repository. Step 3 regenerates it from AACT.

## Outcome definitions

- **Terminated** (event 1) and **completed** (event 2) are the two ways a trial can end, and both need an actual completion date.
- Trials still running or suspended, and trials with unknown status, are **censored**: they are counted as observed up to the snapshot date (or their last verification date for unknown status).
- Withdrawn trials and trials that have not started recruiting are excluded.

## Tools

Python, pandas, lifelines, matplotlib, seaborn, PostgreSQL (AACT).

## Author

**Shivam Singh** · [LinkedIn](https://www.linkedin.com/in/shivamnsingh/)

*Data: ClinicalTrials.gov via AACT (Clinical Trials Transformation Initiative). The analysis is for learning and portfolio purposes and is not medical or regulatory advice.*