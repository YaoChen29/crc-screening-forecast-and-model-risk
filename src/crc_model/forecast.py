from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from crc_model.config import value


@dataclass(frozen=True)
class ForecastRow:
    scenario: str
    forecast_type: str
    year: int
    beginning_stock: float
    new_age_eligible: float
    newly_lapsed: float
    other_screen_exits: float
    age_outs: float
    available_pre_test_stock: float
    first_time_tests: float
    repeat_tests: float
    total_tests: float
    ending_stock: float
    positive_results: float
    followup_colonoscopies: float
    guidance_floor_effect: float


def _repeat_tests(
    year_index: int,
    first_time_history: list[float],
    retention: float,
    config: dict[str, Any],
) -> float:
    if year_index == 0:
        eligible = value(config, "completed_tests_2024_q4")
    elif year_index == 1:
        eligible = value(config, "completed_tests_2025")
    elif year_index == 2:
        eligible = value(config, "guidance_2026_mid")
    else:
        eligible = first_time_history[year_index - 3]
    return eligible * retention


def forecast_scenario(
    config: dict[str, Any],
    scenario_name: str,
    *,
    guidance_calibrated: bool = False,
    overrides: dict[str, float] | None = None,
) -> list[ForecastRow]:
    assumptions = dict(config["scenarios"][scenario_name])
    if overrides:
        assumptions.update(overrides)
    years = config["metadata"]["forecast_years"]
    population = value(config, "census_population_45_75_tn_excluded")
    gap_people = value(config, "census_standardized_gap_people")
    age_in_rate = value(config, "age_45_49_gap_rate")
    age_out_rate = value(config, "age_65_75_gap_rate")
    entrant = config["observed"]["entrant_population"]["values"]
    age_out = config["observed"]["age_out_population"]["values"]

    beginning = gap_people * assumptions["average_risk"] * assumptions["clinical_share"]
    first_time_history: list[float] = []
    rows: list[ForecastRow] = []
    for index, year in enumerate(years):
        new_age = (
            entrant[index]
            * age_in_rate
            * assumptions["average_risk"]
            * assumptions["clinical_share"]
        )
        lapsed = (
            (population - gap_people)
            * assumptions["average_risk"]
            * assumptions["clinical_share"]
            * assumptions["lapse_rate"]
        )
        other_exits = beginning * assumptions["other_screen_exit"]
        age_outs = (
            age_out[index]
            * age_out_rate
            * assumptions["average_risk"]
            * assumptions["clinical_share"]
        )
        available = max(0.0, beginning + new_age + lapsed - other_exits - age_outs)
        coverage = min(
            assumptions["coverage_2027"] + index * assumptions["coverage_ramp"],
            assumptions["coverage_cap"],
        )
        penetration = min(
            assumptions["penetration_2027"] + index * assumptions["penetration_ramp"],
            assumptions["penetration_cap"],
        )
        first_time = min(
            available,
            available
            * coverage
            * assumptions["provider_reach"]
            * penetration
            * assumptions["completion"],
        )
        repeat = _repeat_tests(index, first_time_history, assumptions["repeat_retention"], config)
        raw_total = first_time + repeat
        floor_effect = 0.0
        if guidance_calibrated and scenario_name == "downside" and year == 2027:
            floor = (
                value(config, "guidance_2026_low")
                * config["guidance_calibration"]["floor_fraction"]
            )
            calibrated_total = max(raw_total, floor)
            floor_effect = calibrated_total - raw_total
            first_time += floor_effect
        total = first_time + repeat
        ending = available - first_time
        positive = total * assumptions["positive_rate"]
        followup = positive * assumptions["followup_rate"]
        rows.append(
            ForecastRow(
                scenario=scenario_name,
                forecast_type="guidance_calibrated" if guidance_calibrated else "raw",
                year=year,
                beginning_stock=beginning,
                new_age_eligible=new_age,
                newly_lapsed=lapsed,
                other_screen_exits=other_exits,
                age_outs=age_outs,
                available_pre_test_stock=available,
                first_time_tests=first_time,
                repeat_tests=repeat,
                total_tests=total,
                ending_stock=ending,
                positive_results=positive,
                followup_colonoscopies=followup,
                guidance_floor_effect=floor_effect,
            )
        )
        first_time_history.append(first_time)
        beginning = ending
    return rows


def run_forecast(config: dict[str, Any]) -> list[dict[str, object]]:
    rows: list[ForecastRow] = []
    for scenario in ("downside", "base", "upside"):
        rows.extend(forecast_scenario(config, scenario))
    rows.extend(forecast_scenario(config, "downside", guidance_calibrated=True))
    return [asdict(row) for row in rows]
