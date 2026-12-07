# Methodology

## Objective

Identify which characteristics of a clinical trial are associated with early termination, and measure how well termination can be predicted using only information known when the trial starts.

## Data and outcome definition

Each row is one interventional trial with an actual start date from 2008 onwards, extracted from AACT. Time is measured in months (days divided by 30.4375) from the actual start date to the end date.

**Outcome coding.** Terminated trials are coded `1` and completed trials `2`. Trials that are still running (recruiting, active not recruiting, enrolling by invitation, suspended) are coded `0` and censored at the data snapshot date. Trials with status UNKNOWN (not verified for two or more years) are also coded `0`, but censored at their last verification date. Withdrawn trials and other statuses (such as not yet recruiting) are excluded. Terminated and completed trials are kept only if their completion date is an actual date, not an estimate, and trials with a duration of zero days or less are dropped.

Termination is the event of interest, and completion is a **competing event**: a completed trial can no longer be terminated.

## Train/test design

The data is split **by time, not at random**. Trials starting before 2019 train the models, and trials starting in 2019 or later test them. This mimics real use, where a model built on past trials predicts future ones.

Because most trials starting after 2021 are still running, test performance is reported both for all 2019+ trials and for the 2019 to 2021 starts, which have had more time to reach an outcome. The 2019 to 2021 figure is the headline test result.

## Feature preparation

- Ten features are used: phase, sponsor class, masking, allocation, intervention model, primary purpose, number of arms, oncology flag, number of countries and number of facilities.
- Number of facilities is log-transformed because it is highly skewed.
- Individual sponsors (about 56 training trials) are merged into "other" because their estimate was unstable.
- Missing values are filled with the median of the training data, and the same value is applied to the test data, so nothing from the test period influences preprocessing.
- Categorical variables are one-hot encoded with one category dropped per variable as the reference. The test table is aligned to the training columns.
- Enrollment is excluded because for finished trials it is the actual enrollment, which is influenced by how the trial ended (leakage).

## Models

**Cox proportional hazards model.** Models the termination hazard as a baseline hazard multiplied by an effect for each feature. A hazard ratio above 1 means faster termination than the reference group, below 1 means slower. A small ridge penalty (`0.01`) stabilises estimates. In this model, ongoing and completed trials are treated as censored.

**Proportional hazards check.** The Cox model assumes each feature's effect is constant over time. Tests and plots of the scaled Schoenfeld residuals flagged violations for some variables, including phase. With more than 80,000 trials, even small departures show up as significant, so plots were used alongside the tests.

**Phase-stratified Cox model.** Gives each phase its own baseline hazard so the phase effect is not forced to be constant. It is used to read the effects of the other variables (hazard ratios). The standard Cox model is used for prediction, because the concordance index of a stratified model ignores the separate baselines and understates its ranking ability.

**Kaplan-Meier curves.** Non-parametric survival curves by group, used for descriptive comparison. They are unadjusted, and because they treat completion as censoring they overstate termination.

**Aalen-Johansen estimator.** Estimates the cumulative incidence of termination and of completion together, correctly accounting for the competing event. Used to compare the naive estimate (1 minus Kaplan-Meier) with the competing-risks estimate.

## Evaluation

- **Discrimination:** the concordance index (C-index) on the training set, the full test set and the 2019 to 2021 test starts. 0.5 is chance and 1.0 is perfect ranking.
- **Calibration:** test trials (2019 to 2021 starts) are sorted by predicted risk into five equal groups. For each group the mean predicted probability of termination at 12, 24 and 36 months is compared with the observed probability from a Kaplan-Meier estimate.

## Main results

| Result | Value |
|---|---|
| C-index, training | 0.64 |
| C-index, test (2019 to 2021 starts) | 0.63 |
| Industry vs federal sponsor, hazard ratio | 1.76 (95% CI 1.60 to 1.94); 1.53 without countries and facilities |
| NIH vs federal sponsor, hazard ratio | 0.54 |
| Termination within 36 months, industry (competing risks / naive) | 9.4% / 15.2% |
| Termination within 36 months, other sponsors (competing risks / naive) | 4.6% / 6.5% |

## Robustness check

Because number of countries and number of facilities may partly reflect the outcome, all models were refitted without them.

| | With both features | Without |
|---|---|---|
| C-index, train | 0.637 | 0.626 |
| C-index, test (2019 to 2021 starts) | 0.634 | 0.623 |
| Industry hazard ratio, standard Cox | 1.78 | 1.54 |
| Industry hazard ratio, phase-stratified Cox | 1.76 | 1.53 |

The loss in discrimination is about 0.01, so these features do not drive predictive performance. The industry hazard ratio rises from about 1.5 to about 1.8 when they are included. One possible explanation is that industry trials tend to run at more sites and in more countries, so adjusting for scale raises the industry estimate. The data cannot tell this apart from partial leakage, so the hazard ratio is reported as a range. The competing-risks cumulative incidence results do not use these features and are unaffected.

## Limitations

- Recently started trials are mostly ongoing, so results for them are less certain.
- Number of countries and number of facilities come from a registry snapshot taken after the trials ran. The registry overwrites planned values with actual ones, so these two features may partly reflect what happened during the trial. Enrollment, which has the same problem more strongly, was excluded.
- The model underestimates termination for the highest-risk group (about 21% observed against 16% predicted at 36 months).
- Proportional hazards is violated for some variables. Phase is stratified, but other effects are averages over time.
- Many drivers of termination (recruitment, funding, safety) are not in the data, so discrimination is moderate.
- Results are associations, not causal effects. Sponsor type, phase and design overlap.