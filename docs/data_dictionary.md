# Data Dictionary

Source: AACT (ClinicalTrials.gov) database, built by `src/data_pipeline`.  
File: `data/processed/trials_survival.csv`
Rows: 264,559 (one per clinical trial) | Columns: 18

## Identifiers and outcome

| Column | Type | Description |
|---|---|---|
| `nct_id` | text | Unique trial identifier (NCT number). Used only to identify rows, never as a model feature. |
| `status` | text | Registry overall status after cleaning (upper-case, underscores). Kept for reference, but **not** used as a feature because the outcome is derived from it. |
| `event` | integer | Outcome code. `0` = censored (still ongoing), `1` = terminated, `2` = completed. Status mapping: TERMINATED becomes 1, COMPLETED becomes 2, RECRUITING, ACTIVE_NOT_RECRUITING, ENROLLING_BY_INVITATION and SUSPENDED become 0, and trials with status UNKNOWN (not verified for 2 or more years) become 0 and are censored at their last verification date. Withdrawn trials and other statuses, such as not yet recruiting, are excluded. Terminated and completed trials are kept only if their completion date is an actual (not estimated) date. |
| `duration_days` | number | Days from actual start date to the end date: the completion date for terminated and completed trials, the last verification date for UNKNOWN-status trials, and the data snapshot date for other ongoing trials. Rows with a duration of zero or less are dropped. |
| `duration_months` | number | `duration_days / 30.4375`. This is the time variable in the survival models. |
| `start_year` | integer | Year the trial started. Used only to split training (before 2019) from testing (2019 onwards). |

## Trial characteristics (model features)

| Column | Type | Description | Reference group in model |
|---|---|---|---|
| `phase` | category | Development phase (early phase 1, phase 1, phase 1/2, phase 2, phase 2/3, phase 3, phase 4, not applicable). | Early phase 1 |
| `lead_sponsor_class` | category | Type of lead sponsor: industry, NIH, other US federal (FED), network, other government, other, individual, unknown. Individual sponsors are merged into "other" in the models. | FED |
| `masking` | category | Blinding: none, single, double, triple, quadruple, unknown. | Double |
| `allocation` | category | Randomized, non-randomized, not applicable, unknown. | Non-randomized |
| `intervention_model` | category | Design: parallel, crossover, factorial, sequential, single group, unknown. | Crossover |
| `primary_purpose` | category | Treatment, prevention, diagnostic, supportive care, screening, health services research, basic science, device feasibility, other, unknown. | Basic science |
| `number_of_arms` | number | Number of study arms. About 862 values missing, filled with the training median. | n/a |
| `oncology` | 0/1 | 1 if any MeSH condition term of the trial contains "neoplasm" (case-insensitive), otherwise 0. | n/a |
| `n_countries` | number | Number of countries with study sites. Taken from the registry snapshot, so it may reflect sites added or dropped over the trial. | n/a |
| `number_of_facilities` | number | Number of study sites. Log-transformed (`log_facilities = log(1 + sites)`) in the models because it is heavily skewed. Same snapshot caveat as above. | n/a |

## Excluded from the models on purpose

| Column | Reason |
|---|---|
| `nct_id` | Identifier only. |
| `status` | Defines the outcome (leakage). |
| `duration_days` | Duplicate of `duration_months`. |
| `enrollment` | For finished trials it records the *actual* enrollment, which is shaped by how the trial ended (terminated trials often enrol fewer people), so it leaks the outcome. |
| `enrollment_type` | Tied to `enrollment` (actual vs estimated). |

## Derived columns created in the notebooks

| Column | Description |
|---|---|
| `termination_event` | 1 if `event == 1`, otherwise 0. Used by the Cox models, which treat ongoing and completed trials as censored. |
| `log_facilities` | `log(1 + number_of_facilities)`. |