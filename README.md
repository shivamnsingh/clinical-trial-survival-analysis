# Predicting clinical trial termination: a competing-risks survival analysis

**Decision this supports:** a sponsor planning a trial wants to know how likely it is to be
terminated early, and how that risk evolves over time, based on design choices made at registration.

Data: ClinicalTrials.gov via the AACT database (https://aact.ctti-clinicaltrials.org).

## Study design

| Item | Choice |
|---|---|
| Population | Interventional studies with an **actual** start date from 2008 onward |
| Time origin | Actual start date |
| Event 1 | Terminated (actual completion date = stop date) |
| Competing event 2 | Completed |
| Censored | Recruiting, active, enrolling by invitation, suspended: censored at the snapshot date. Unknown status: censored at last verification date |
| Excluded | Not yet recruiting; withdrawn (no actual start, so no valid time origin; add as a sensitivity analysis) |
| Models | Cox PH (cause-specific), Fine-Gray (R), Random Survival Forest benchmark |
| Validation | Train on trials starting before 2019, test on 2019 onward |

## Known limitation: outcome leakage

ClinicalTrials.gov overwrites planned values with actual ones once a trial finishes. So
`enrollment` (when type is ACTUAL), `number_of_facilities` and completion dates describe
the end state, not the plan. They are in the dataset for sensitivity analysis only. The main
model uses design-only features: phase, sponsor class, masking, allocation, intervention
model, primary purpose, number of arms, oncology flag. `why_stopped` is excluded for the same reason.

## Run it

```bash
pip install -r requirements.txt
export AACT_USER=your_username AACT_PASSWORD=your_password   # from AACT > Settings > Database access
python build_dataset.py --check     # look at status counts and missing dates first
python build_dataset.py             # writes data/trials_survival.csv
python fit_cox.py                   # Cox model, PH test, temporal validation, CIF plot
```

## Before trusting results

1. In `extract_cohort.sql`, the lines marked `(VERIFY)` (`sponsors.agency_class`,
   `sponsors.lead_or_collaborator`, `designs.*`) came from memory. Confirm them on the AACT Schema page.
2. Read the `--check` output: confirm `overall_status` values, how many terminated trials have an actual completion date, and the snapshot date.
3. Later start years have shorter follow-up. Compare models at a fixed horizon (e.g. 24 months) using time-dependent AUC.

## Next steps

- Fine-Gray model in R; Random Survival Forest and gradient-boosted survival in scikit-survival
- Calibration plots at 12 / 24 / 36 months
- Group MeSH conditions into therapeutic areas
- Streamlit scorecard: enter a trial design, get a risk curve and hazard ratios in plain English
