from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any

from crc_model.brfss import TRAINING_FEATURES, assert_no_leakage
from crc_model.forecast import forecast_scenario
from crc_model.ranking import load_state_features, rank_states

EXPECTED = {
    "gap_people": 35_709_299,
    "base_2027_total": 315_964.903386853,
    "base_2032_total": 2_337_734.487564087,
    "top5": ["CA", "TX", "FL", "NY", "PA"],
}


def validate(config: dict[str, Any], root: str | Path = ".") -> list[dict[str, object]]:
    root = Path(root)
    checks: list[dict[str, object]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "status": "PASS" if passed else "FAIL", "detail": detail})

    gap = config["observed"]["census_standardized_gap_people"]["value"]
    record("observed_gap_control", gap == EXPECTED["gap_people"], str(gap))

    base = forecast_scenario(config, "base")
    record(
        "excel_parity_base_2027",
        math.isclose(base[0].total_tests, EXPECTED["base_2027_total"], abs_tol=0.01),
        f"{base[0].total_tests:.6f}",
    )
    record(
        "excel_parity_base_2032",
        math.isclose(base[-1].total_tests, EXPECTED["base_2032_total"], abs_tol=0.01),
        f"{base[-1].total_tests:.6f}",
    )
    for scenario in ("downside", "base", "upside"):
        rows = forecast_scenario(config, scenario)
        record(
            f"{scenario}_total_identity",
            all(
                math.isclose(row.total_tests, row.first_time_tests + row.repeat_tests)
                for row in rows
            ),
            "total tests = first-time + repeat",
        )
        record(
            f"{scenario}_stock_conservation",
            all(
                math.isclose(
                    row.ending_stock,
                    row.beginning_stock
                    + row.new_age_eligible
                    + row.newly_lapsed
                    - row.other_screen_exits
                    - row.age_outs
                    - row.first_time_tests,
                    abs_tol=1e-6,
                )
                for row in rows
            ),
            "beginning + inflows - exits - first-time = ending",
        )
        record(
            f"{scenario}_bounds",
            all(
                row.ending_stock >= 0
                and row.followup_colonoscopies <= row.positive_results <= row.total_tests
                for row in rows
            ),
            "nonnegative stock and follow-up <= positives <= tests",
        )

    state_age_path = root / "data/processed/state_age_funnel_2024.csv"
    with state_age_path.open(newline="", encoding="utf-8") as handle:
        state_age = list(csv.DictReader(handle))
    keys = {(row["state_abbr"], row["age_segment"]) for row in state_age}
    record("state_age_unique_keys", len(state_age) == 153 and len(keys) == 153, str(len(keys)))
    tn_rows = [row for row in state_age if row["state_abbr"] == "TN"]
    record(
        "tennessee_missing_not_zero",
        len(tn_rows) == 3
        and all(
            row["gap_rate"] == "" and row["screening_gap_population_base"] == "" for row in tn_rows
        ),
        f"TN rows={len(tn_rows)}",
    )

    features = load_state_features(str(root / "data/processed/state_ranking_features.csv"))
    top5 = [row["state_abbr"] for row in rank_states(features, config["ranking_weights"])[:5]]
    record("ranking_top5_parity", top5 == EXPECTED["top5"], str(top5))
    try:
        assert_no_leakage(TRAINING_FEATURES)
        record("target_and_state_leakage", True, "denylist clear")
    except ValueError as exc:
        record("target_and_state_leakage", False, str(exc))
    return checks
