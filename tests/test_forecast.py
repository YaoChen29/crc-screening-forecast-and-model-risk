from __future__ import annotations

import math
from pathlib import Path

from crc_model.config import load_config
from crc_model.forecast import forecast_scenario

ROOT = Path(__file__).parents[1]
CONFIG = load_config(ROOT / "configs/scenarios.yaml")


def test_locked_excel_parity() -> None:
    base = forecast_scenario(CONFIG, "base")
    assert math.isclose(base[0].total_tests, 315_964.903386853, abs_tol=0.01)
    assert math.isclose(base[-1].total_tests, 2_337_734.487564087, abs_tol=0.01)


def test_stock_conservation_and_flow_ordering() -> None:
    for scenario in ("downside", "base", "upside"):
        rows = forecast_scenario(CONFIG, scenario)
        for row in rows:
            assert math.isclose(row.total_tests, row.first_time_tests + row.repeat_tests)
            expected_end = (
                row.beginning_stock
                + row.new_age_eligible
                + row.newly_lapsed
                - row.other_screen_exits
                - row.age_outs
                - row.first_time_tests
            )
            assert math.isclose(row.ending_stock, expected_end, abs_tol=1e-6)
            assert row.ending_stock >= 0
            assert row.followup_colonoscopies <= row.positive_results <= row.total_tests


def test_three_year_lag() -> None:
    base = forecast_scenario(CONFIG, "base")
    retention = CONFIG["scenarios"]["base"]["repeat_retention"]
    assert math.isclose(base[0].repeat_tests, 6400 * retention)
    assert math.isclose(base[1].repeat_tests, 87000 * retention)
    assert math.isclose(base[2].repeat_tests, 237500 * retention)
    assert math.isclose(base[3].repeat_tests, base[0].first_time_tests * retention)


def test_guidance_floor_is_separate() -> None:
    raw = forecast_scenario(CONFIG, "downside")
    calibrated = forecast_scenario(CONFIG, "downside", guidance_calibrated=True)
    assert raw[0].guidance_floor_effect == 0
    assert calibrated[0].total_tests == 230000 * 0.85
    assert calibrated[0].guidance_floor_effect > 0
    assert all(row.guidance_floor_effect == 0 for row in calibrated[1:])
