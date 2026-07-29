from __future__ import annotations

from pathlib import Path

from crc_model.config import load_config
from crc_model.simulation import simulate

ROOT = Path(__file__).parents[1]
CONFIG = load_config(ROOT / "configs/scenarios.yaml")


def test_simulation_seed_is_reproducible() -> None:
    first = simulate(CONFIG, draws=100, seed=11)
    second = simulate(CONFIG, draws=100, seed=11)
    assert first == second
    assert all(
        row["p10_total_tests"] <= row["p50_total_tests"] <= row["p90_total_tests"] for row in first
    )
