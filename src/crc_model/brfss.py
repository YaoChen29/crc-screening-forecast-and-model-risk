from __future__ import annotations

from pathlib import Path
from typing import Any

RAW_COLUMNS = [
    "_CRCREC3",
    "_AGE80",
    "_STATE",
    "_LLCPWT",
    "_STSTR",
    "_PSU",
    "PERSDOC3",
    "CHECKUP1",
    "MEDCOST1",
    "PRIMINS2",
    "_HLTHPL2",
    "SEXVAR",
    "_RACEGR3",
    "_INCOMG1",
    "_EDUCAG",
]

TRAINING_FEATURES = [
    "_AGE80",
    "has_provider",
    "checkup_12m",
    "cost_barrier",
    "insured_any",
    "payer_group",
    "income_group",
    "education_group",
]

LEAKAGE_DENYLIST = {
    "_CRCREC3",
    "_CLNSCP2",
    "_SGMSCP2",
    "_RFBLDS6",
    "_STOLDN2",
    "_VIRCOL2",
    "crc_status",
    "patient_segment",
    "screening_gap",
    "_STATE",
}


def read_xpt(path: str | Path):
    try:
        import pyreadstat
    except ImportError as exc:
        raise RuntimeError("Install benchmark extras: pip install -e '.[benchmark]'") from exc
    frame, metadata = pyreadstat.read_xport(str(path), usecols=RAW_COLUMNS)
    return frame, metadata


def derive_cohort(frame):
    """Reproduce the SAS cohort and access-variable mappings."""
    import numpy as np

    allowed_states = {
        1,
        2,
        4,
        5,
        6,
        8,
        9,
        10,
        11,
        12,
        13,
        15,
        16,
        17,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28,
        29,
        30,
        31,
        32,
        33,
        34,
        35,
        36,
        37,
        38,
        39,
        40,
        41,
        42,
        44,
        45,
        46,
        47,
        48,
        49,
        50,
        51,
        53,
        54,
        55,
        56,
    }
    cohort = frame[
        frame["_STATE"].isin(allowed_states)
        & frame["_AGE80"].between(45, 75, inclusive="both")
        & frame[["_LLCPWT", "_STSTR", "_PSU"]].notna().all(axis=1)
    ].copy()
    cohort["screening_gap"] = np.select(
        [cohort["_CRCREC3"].eq(1), cohort["_CRCREC3"].isin([2, 3])],
        [0.0, 1.0],
        default=np.nan,
    )
    cohort["has_provider"] = np.select(
        [cohort["PERSDOC3"].isin([1, 2]), cohort["PERSDOC3"].eq(3)], [1.0, 0.0], np.nan
    )
    cohort["checkup_12m"] = np.select(
        [cohort["CHECKUP1"].eq(1), cohort["CHECKUP1"].isin([2, 3, 4, 8])],
        [1.0, 0.0],
        np.nan,
    )
    cohort["cost_barrier"] = np.select(
        [cohort["MEDCOST1"].eq(1), cohort["MEDCOST1"].eq(2)], [1.0, 0.0], np.nan
    )
    cohort["insured_any"] = np.select(
        [cohort["_HLTHPL2"].eq(1), cohort["_HLTHPL2"].eq(2)], [1.0, 0.0], np.nan
    )
    payer = np.select(
        [
            cohort["PRIMINS2"].isin([1, 2]),
            cohort["PRIMINS2"].isin([3, 4]),
            cohort["PRIMINS2"].isin([5, 6]),
            cohort["PRIMINS2"].isin([7, 8]),
            cohort["PRIMINS2"].isin([9, 10]),
            cohort["PRIMINS2"].eq(88),
        ],
        [1, 2, 3, 4, 5, 6],
        default=9,
    )
    cohort["payer_group"] = payer
    cohort["income_group"] = cohort["_INCOMG1"].where(cohort["_INCOMG1"].isin(range(1, 8)), 9)
    cohort["education_group"] = cohort["_EDUCAG"].where(cohort["_EDUCAG"].isin(range(1, 5)), 9)
    return cohort


def assert_no_leakage(features: list[str]) -> None:
    leaked = LEAKAGE_DENYLIST.intersection(features)
    if leaked:
        raise ValueError(f"Target leakage/state leakage in training features: {sorted(leaked)}")


def cohort_controls(frame: Any, cohort: Any) -> dict[str, int]:
    return {
        "raw_rows": len(frame),
        "cohort_rows": len(cohort),
        "valid_outcome_rows": int(cohort["screening_gap"].notna().sum()),
    }
