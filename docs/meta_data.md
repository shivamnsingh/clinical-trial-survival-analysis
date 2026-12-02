
# Data Dictionary: `data/processed/trials_survival.csv`

## Overview

- **Unit of analysis:** one row per clinical trial (`nct_id` is unique).
- **Rows:** 264,559 interventional trials (before the rebuild; may change slightly).
- **Source:** ClinicalTrials.gov via the AACT database (`ctgov` schema), cloud database.
- **Pulled on:** [fill in after the final run]
- **Inclusion:** interventional studies with an actual start date on or after 2008-01-01 and a known status.
- **Exclusions:** withdrawn and not-yet-recruiting trials; terminated or completed trials without an actual completion date; trials with a zero or negative follow-up time.
- **Time origin:** actual start date.
- **Follow-up cutoff for ongoing trials:** the date the pipeline was run (AACT's own download date field was empty).

## Outcome and time

| Column              | Type  | Description                                                                                                                                                                                                        |
| ------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `event`           | int   | 0 = censored, 1 = terminated, 2 = completed. Terminated is the event of interest and completed is the competing event                                                                                              |
| `duration_days`   | int   | Days from start date to end date. End date is the actual completion date for terminated and completed trials, the last verification date for unknown-status trials, and the pull date for all other ongoing trials |
| `duration_months` | float | `duration_days` / 30.4375                                                                                                                                                                                        |

## Identifiers and bookkeeping

| Column         | Type   | Description                                                                                                                                                                          |
| -------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `nct_id`     | string | ClinicalTrials.gov identifier                                                                                                                                                        |
| `status`     | string | Registry overall status, normalized: COMPLETED, TERMINATED, RECRUITING, ACTIVE_NOT_RECRUITING, ENROLLING_BY_INVITATION, SUSPENDED, UNKNOWN. Used to build `event`, not a predictor |
| `start_year` | int    | Year of the actual start date. Used for the temporal train/test split, not a predictor                                                                                               |

## Predictors known at registration (used in the main model)

| Column                 | Type   | Description                                              | Values / notes                                                                                                                    |
| ---------------------- | ------ | -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `phase`              | string | Development phase                                        | EARLY_PHASE1, PHASE1, PHASE1_PHASE2, PHASE2, PHASE2_PHASE3, PHASE3, PHASE4, NOT_APPLICABLE, UNKNOWN                               |
| `lead_sponsor_class` | string | Type of lead sponsor                                     | INDUSTRY, NIH, FED, OTHER_GOV, NETWORK, INDIV, OTHER, UNKNOWN (FED is inferred from the model's reference category)               |
| `masking`            | string | Blinding level                                           | NONE, SINGLE, DOUBLE, TRIPLE, QUADRUPLE, UNKNOWN                                                                                  |
| `allocation`         | string | How participants are assigned to groups                  | RANDOMIZED, NON_RANDOMIZED, NOT_APPLICABLE (single-group trials), UNKNOWN                                                         |
| `intervention_model` | string | How groups receive interventions                         | PARALLEL, CROSSOVER, FACTORIAL, SEQUENTIAL, SINGLE_GROUP, UNKNOWN                                                                 |
| `primary_purpose`    | string | Main aim of the trial                                    | TREATMENT, PREVENTION, DIAGNOSTIC, SCREENING, SUPPORTIVE_CARE, BASIC_SCIENCE, HEALTH_SERVICES_RESEARCH, DEVICE_FEASIBILITY, OTHER |
| `number_of_arms`     | float  | Number of treatment groups                               | 862 missing before modelling; fill or drop                                                                                        |
| `oncology`           | int    | 1 if any MeSH condition term contains "neoplasm", else 0 | A keyword flag, so it's approximate                                                                                               |

## Fields that may leak the outcome (not used in the main model)

| Column                   | Type   | Description                             | Why excluded                                                                                                               |
| ------------------------ | ------ | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `enrollment`           | float  | Number of participants                  | The registry replaces the planned number with the actual number at the end, so it reflects the trial's outcome. 21 missing |
| `enrollment_type`      | string | ACTUAL or ESTIMATED                     | 25 missing. Tells you whether `enrollment` is a plan or an end result                                                    |
| `number_of_facilities` | int    | Number of study sites                   | Counted from the current facilities list, which changes over a trial's life                                                |
| `n_countries`          | int    | Number of distinct countries with sites | Same reason as facilities                                                                                                  |

## Known data quality notes

- Unknown-status trials (about 32,000 before filtering) are censored at their last verification date. If some were quietly abandoned, termination may be understated.
- Registry values change over time, so rerunning the pipeline on a later date can shift counts.
- `allocation` had 63,745 missing values in the first build because AACT's "NA" value was read as missing. The rebuild labels it NOT_APPLICABLE.
