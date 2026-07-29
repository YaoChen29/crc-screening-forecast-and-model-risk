# CRC screening forecast and model risk

**Research question:** How large is the U.S. colorectal-cancer screening gap, how could a
blood-based screening pathway scale through 2032, and which conclusions remain stable when
inputs and state-prioritization weights change?

This repository is a reproducible Python/SAS workflow integrating 2024 BRFSS and 2024 Census
data. It is a decision-science and model-risk project—not a trading strategy, clinical tool,
causal analysis, or validated company sales forecast.

## Download the Excel model

[Download CRC Patient Forecast Model v1.0.0](https://github.com/YaoChen29/crc-screening-forecast-and-model-risk/releases/download/v1.0.0/CRC_Patient_Forecast_Model_v1.0.0.xlsx)

The downloadable workbook contains the 2027–2032 dynamic stock-flow forecast, scenario assumptions, state prioritization, source references, and embedded QA checks.

![Input-uncertainty fan chart](results/figures/forecast_fan_chart.svg)

## Results in 60 seconds

- The Census-standardized screening-gap point estimate is **35.7M people** across available
  states/DC; Tennessee is missing, never coded as zero. This point estimate intentionally has no
  national confidence interval attached.
- The separate BRFSS complex-survey national gap rate is **29.75% (design-based 95% CI
  29.29%–30.21%; n=223,617)** using `_LLCPWT`, `_STSTR`, and `_PSU`.
- The uncalibrated Base stock-flow rebuilds the locked model: **315,965 completed tests in 2027**
  and **2,337,734 in 2032**. Under 10,000 independent input draws, the 2032 P10/P50/P90 values are
  **1.69M / 2.10M / 2.59M**. These are an *input-uncertainty simulation envelope*, not a
  confidence or prediction interval.
- Base state prioritization reproduces **CA, TX, FL, NY, PA**. Under 5,000 prespecified weight
  perturbations, each appears in the top five at least 99.98% of the time; this frequency is not a
  probability that a state is “truly best.”

```mermaid
flowchart LR
    A["BRFSS microdata"] --> B["Complex-survey estimates"]
    C["Census population"] --> D["State-age screening-gap point estimates"]
    B --> D
    D --> E["Dynamic stock-flow forecast"]
    E --> F["Full-path input uncertainty"]
    D --> G["State ranking stability"]
    F --> H["Decision memo and model-risk limits"]
    G --> H
```

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make demo
make test
```

The installed CLI exposes the requested interfaces:

```bash
crc-model forecast --config configs/scenarios.yaml
crc-model simulate --draws 10000 --seed 20260728
crc-model benchmark --data data/raw/LLCP2024.XPT
crc-model validate
```

`make demo` uses only committed aggregate data and Python's standard library. `make benchmark`
requires `pip install -e ".[benchmark]"` and a local BRFSS XPT. `make download` retrieves only the
official CDC/Census files and records new checksums; raw data stay gitignored.

## What is modeled

The yearly conservation identity is:

```text
ending stock = beginning stock + new age-eligible + newly lapsed
               - other-screening exits - age-outs - first-time blood tests
total tests  = first-time tests + repeat tests from the strict three-year lag
```

Observed inputs, company-reported actuals/guidance, cohort-shift proxies, and illustrative
assumptions are labeled separately in `configs/scenarios.yaml`. The default public forecast is
**raw**. A separate `guidance_calibrated` 2027 Downside output applies the illustrative 85% floor
and reports the exact floor effect; it does not contaminate the raw forecast.

## Predictive benchmark

The optional experiment asks: **Do access-related variables improve out-of-state prediction of
CRC screening gaps beyond a prevalence-only baseline?** It compares a weighted prevalence-only
baseline, regularized logistic regression, and a fixed gradient-boosting specification using
five-fold `StratifiedGroupKFold` by state. Weighted ROC-AUC, PR-AUC, Brier score, log loss, and
calibration are reported. Race and sex are excluded from training and reserved for subgroup
evaluation. `_CRCREC3`, screening modalities, derived outcome variables, and state ID are blocked
as leakage. On the locked 2024 file, the fixed tree specification achieved weighted ROC-AUC
**0.762** and Brier score **0.166**, compared with **0.485** and **0.209** for the prevalence-only
baseline. These are out-of-state predictive results, not causal effects or survey estimates.

## Repository map

```text
src/crc_model/       forecast, simulation, ranking, benchmark, validation, CLI
sas/                 design-based validation reference
configs/             auditable observed inputs and assumptions
data/processed/      153 state-age rows, 51 state totals, ranking features
data/reference/      source manifest, data dictionary, design-based national estimate
results/             reproducible tables and SVG figures
docs/                decision memo, model card, KPI note, walkthrough
release_assets/      local release candidates; Office/PDF files are gitignored
```

## Limitations

- BRFSS is self-reported and cross-sectional; design-based prevalence estimation remains a SAS
  validation task, not a predictive-model output.
- The 35.7M point estimate standardizes state-age rates to Census population. Summed state bounds
  are not a valid national 95% CI and are not published as one.
- Commercial parameters and their independent Beta-PERT distributions are transparent modeling
  assumptions. Correlated payer/provider adoption could widen or reshape the envelope.
- The cohort shift holds 2024 age cohorts forward without post-2024 survival or migration.
- CMS colonoscopy utilization is a historical readiness proxy, not spare follow-up capacity.
- No revenue, price target, alpha, market microstructure, C++, deep learning, or stock backtest is
  claimed.

See [executive memo](docs/executive_decision_memo.md), [model card](docs/model_card.md), and
[company KPI note](docs/company_kpi_note.md). Code is MIT licensed; aggregate data use is covered
by [DATA_USE_NOTICE.md](DATA_USE_NOTICE.md).
