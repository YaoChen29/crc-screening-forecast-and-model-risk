# Ten-minute interview walkthrough

## 0:00–1:00 — Problem

I wanted to estimate the CRC screening gap, translate it into an auditable patient stock-flow, and
test whether the decision changes when uncertain inputs or ranking weights change.

## 1:00–2:30 — Data and estimands

BRFSS supplies survey-weighted screening status; Census supplies state-age population. I keep two
estimands separate: the direct BRFSS national rate/CI and the Census-standardized 35.7M point
estimate. Tennessee is missing, not zero.

## 2:30–4:30 — Stock-flow

Explain beginning stock, new age-eligible, newly lapsed, competing-screen exits, age-outs,
first-time tests, ending stock, and the separate strict three-year repeat cohort. Show the 2027 and
2032 Base parity values.

## 4:30–6:00 — Model risk

Explain why the raw forecast is primary. Quantify the 2027 Downside 85% guidance-floor effect and
show the guidance-calibrated version only as a labeled overlay.

## 6:00–7:30 — Uncertainty

Describe truncated survey-rate draws and independent Beta-PERT commercial inputs. State clearly
that P10/P50/P90 is an input-uncertainty envelope, not a confidence or prediction interval.

## 7:30–8:30 — Ranking stability

Explain the six transparent state features, base weights, and 5,000 weight perturbations. Emphasize
that inclusion frequency measures stability to the chosen perturbation design, not truth.

## 8:30–9:30 — Predictive benchmark

Explain the geographic validation question, state-grouped folds, weighted baseline, fixed models,
leakage denylist, and why prediction does not replace survey-design prevalence estimation.

## 9:30–10:00 — Limitations and next data

Name self-report, Tennessee missingness, independent inputs, migration/survival, follow-up capacity,
and the need for observed first-time/repeat, payer, completion, and follow-up data.

