# SAS validation reference

Set `CRC_PROJECT_ROOT` to the cloned repository, place `LLCP2024.XPT` under `data/raw/`,
create `data/intermediate/` and `results/sas/`, then run `run_all.sas` from this directory.

The scripts use `_LLCPWT`, `_STSTR`, and `_PSU` for formal survey estimates and `_AGE80`
for the age 45–75 cohort. The national design-based rate and 95% CI are intentionally
separate from the Census-standardized 35.7M point estimate.

No log is committed: `results/sas/run_all.log` is generated only by a real SAS execution.
The checked-in reference result in `data/reference/brfss_national_design_estimate.csv` comes
from the existing completed SAS `PROC SURVEYFREQ` output (223,617 valid outcomes).

