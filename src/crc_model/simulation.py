from __future__ import annotations

import math
import random
from typing import Any

from crc_model.forecast import forecast_scenario


def _pert(rng: random.Random, low: float, mode: float, high: float, shape: float = 4.0) -> float:
    if not low <= mode <= high:
        raise ValueError("Beta-PERT requires low <= mode <= high")
    if high == low:
        return low
    alpha = 1 + shape * (mode - low) / (high - low)
    beta = 1 + shape * (high - mode) / (high - low)
    return low + rng.betavariate(alpha, beta) * (high - low)


def _truncated_normal(rng: random.Random, mean: float, se: float) -> float:
    for _ in range(100):
        draw = rng.gauss(mean, se)
        if 0 <= draw <= 1:
            return draw
    return min(1.0, max(0.0, mean))


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)


def simulate(
    config: dict[str, Any], draws: int = 10_000, seed: int = 20260728
) -> list[dict[str, object]]:
    """Run full-path input uncertainty; outputs are not confidence/prediction intervals."""
    rng = random.Random(seed)
    scenario_names = ("downside", "base", "upside")
    parameters = tuple(config["scenarios"]["base"])
    by_year: dict[int, list[float]] = {year: [] for year in config["metadata"]["forecast_years"]}

    for _ in range(draws):
        sampled = {
            name: _pert(
                rng,
                min(config["scenarios"][scenario][name] for scenario in scenario_names),
                config["scenarios"]["base"][name],
                max(config["scenarios"][scenario][name] for scenario in scenario_names),
            )
            for name in parameters
        }
        sampled_config = {
            **config,
            "observed": {key: dict(value) for key, value in config["observed"].items()},
        }
        gap = config["observed"]["census_standardized_gap_rate"]
        gap_rate = _truncated_normal(
            rng, gap["value"], config["observed"]["brfss_design_gap_rate"]["se"]
        )
        age_in = config["observed"]["age_45_49_gap_rate"]
        age_out = config["observed"]["age_65_75_gap_rate"]
        sampled_config["observed"]["census_standardized_gap_rate"] = {**gap, "value": gap_rate}
        sampled_config["observed"]["census_standardized_gap_people"] = {
            **config["observed"]["census_standardized_gap_people"],
            "value": gap_rate * config["observed"]["census_population_45_75_tn_excluded"]["value"],
        }
        sampled_config["observed"]["age_45_49_gap_rate"] = {
            **age_in,
            "value": _truncated_normal(rng, age_in["value"], age_in["se"]),
        }
        sampled_config["observed"]["age_65_75_gap_rate"] = {
            **age_out,
            "value": _truncated_normal(rng, age_out["value"], age_out["se"]),
        }
        rows = forecast_scenario(sampled_config, "base", overrides=sampled)
        for row in rows:
            by_year[row.year].append(row.total_tests)

    return [
        {
            "year": year,
            "p10_total_tests": _quantile(values, 0.10),
            "p50_total_tests": _quantile(values, 0.50),
            "p90_total_tests": _quantile(values, 0.90),
            "draws": draws,
            "seed": seed,
            "interval_label": "input-uncertainty simulation envelope",
            "independence_assumption": True,
        }
        for year, values in by_year.items()
    ]
