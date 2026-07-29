from __future__ import annotations

import csv
from pathlib import Path

import pytest

from crc_model.brfss import TRAINING_FEATURES, assert_no_leakage
from crc_model.config import load_config
from crc_model.ranking import load_state_features, rank_states

ROOT = Path(__file__).parents[1]


def test_state_age_keys_and_tennessee_missing() -> None:
    with (ROOT / "data/processed/state_age_funnel_2024.csv").open(
        newline="", encoding="utf-8"
    ) as handle:
        rows = list(csv.DictReader(handle))
    keys = {(row["state_abbr"], row["age_segment"]) for row in rows}
    assert len(rows) == len(keys) == 153
    tn = [row for row in rows if row["state_abbr"] == "TN"]
    assert len(tn) == 3
    assert all(row["gap_rate"] == "" for row in tn)
    assert all(row["screening_gap_population_base"] == "" for row in tn)


def test_machine_readable_csv_has_no_display_numbers() -> None:
    for path in (ROOT / "data/processed").glob("*.csv"):
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        numeric_fields = {
            field
            for field in (rows[0] if rows else {})
            if field.endswith(("_rate", "_se", "_lcl", "_ucl", "_n", "_base"))
            or field.startswith(("census_population", "screening_gap_population"))
        }
        for row in rows:
            for field in numeric_fields:
                assert "," not in row[field]
                assert "%" not in row[field]


def test_top_five_parity() -> None:
    config = load_config(ROOT / "configs/scenarios.yaml")
    rows = load_state_features(str(ROOT / "data/processed/state_ranking_features.csv"))
    ranked = rank_states(rows, config["ranking_weights"])
    assert [row["state_abbr"] for row in ranked[:5]] == ["CA", "TX", "FL", "NY", "PA"]


def test_target_and_state_leakage_guard() -> None:
    assert_no_leakage(TRAINING_FEATURES)
    with pytest.raises(ValueError):
        assert_no_leakage(TRAINING_FEATURES + ["_STATE", "screening_gap"])
