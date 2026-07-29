from __future__ import annotations

from pathlib import Path

from crc_model.config import load_config
from crc_model.validation import validate

ROOT = Path(__file__).parents[1]


def test_end_to_end_validation() -> None:
    checks = validate(load_config(ROOT / "configs/scenarios.yaml"), ROOT)
    assert checks
    assert all(check["status"] == "PASS" for check in checks)
