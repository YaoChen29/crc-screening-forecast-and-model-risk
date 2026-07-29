# Model card: CRC screening forecast and model risk v1.0.0

## Intended use

- Reproduce a transparent 2027–2032 patient stock-flow forecast.
- Separate observed inputs, company guidance, proxies, and illustrative assumptions.
- Stress-test input uncertainty and state-prioritization stability.
- Demonstrate survey-data engineering, validation, model-risk controls, and communication.

## Prohibited use

- Clinical decision-making, patient eligibility, diagnosis, or treatment.
- Causal claims about access variables or demographic groups.
- A validated Guardant Health sales/revenue forecast, security valuation, or price target.
- A confidence/prediction interval interpretation of the simulation envelope.
- Identification or re-identification of BRFSS respondents.

## Data and target

The deterministic model uses 2024 BRFSS aggregate state-age screening-gap estimates and 2024
Census civilian population. The optional individual-level benchmark target is `screening_gap`,
derived from `_CRCREC3`: up-to-date = 0; overdue/never = 1; other codes = missing.

## Validation

- 457,670 raw, 243,277 cohort, and 223,617 valid-outcome controls are specified for the raw-data
  pipeline.
- The deterministic model matches 35,709,299 gap people; Base 2027 = 315,964.903 tests; Base
  2032 = 2,337,734.488 tests; and CA/TX/FL/NY/PA ranking.
- Stock conservation, three-year lag, output ordering, rate bounds, Tennessee missingness, unique
  state-age keys, target leakage, and simulation reproducibility are tested.
- CI runs ruff, pytest, and coverage on Python 3.11.

## Known limitations

- Cross-sectional self-report and survey nonresponse.
- Census-standardized point estimate is not the same estimand as direct national BRFSS rate.
- State rate uncertainty is not a valid basis for summing national confidence bounds.
- Independent Beta-PERT commercial inputs are subjective scenario choices.
- 2024 cohort aging ignores future migration and survival.
- Predictive cross-validation by state tests geographic generalization but does not reproduce the
  complex-survey prevalence estimator.

## Monitoring and change control

Re-run parity tests after any configuration change. Record new source IDs and checksums before
changing observed inputs. Change the version when formulas, target definitions, or estimands
change. Never replace raw outputs with guidance-calibrated outputs without preserving both.

