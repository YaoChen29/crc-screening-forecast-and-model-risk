from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_config(path: str | Path) -> dict[str, Any]:
    """Load the JSON-compatible YAML configuration and validate its data contract."""
    config = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_config(config)
    return config


def validate_config(config: dict[str, Any]) -> None:
    required = {"metadata", "observed", "scenarios", "guidance_calibration", "ranking_weights"}
    missing = required - config.keys()
    if missing:
        raise ValueError(f"Missing configuration sections: {sorted(missing)}")

    years = config["metadata"]["forecast_years"]
    if years != list(range(2027, 2033)):
        raise ValueError("Forecast years must be 2027-2032")

    for name, observed in config["observed"].items():
        if not {"unit", "source_id", "type"} <= observed.keys():
            raise ValueError(f"Observed input {name} lacks unit/source_id/type")

    for scenario_name, scenario in config["scenarios"].items():
        for name, value in scenario.items():
            if not 0 <= value <= 1:
                raise ValueError(f"{scenario_name}.{name} must be in [0, 1]")
        if scenario["coverage_2027"] > scenario["coverage_cap"]:
            raise ValueError(f"{scenario_name} coverage starts above its cap")
        if scenario["penetration_2027"] > scenario["penetration_cap"]:
            raise ValueError(f"{scenario_name} penetration starts above its cap")

    weights = config["ranking_weights"]
    if abs(sum(weights.values()) - 1.0) > 1e-12:
        raise ValueError("Ranking weights must sum to 1")


def value(config: dict[str, Any], name: str) -> float:
    return float(config["observed"][name]["value"])
