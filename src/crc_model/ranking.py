from __future__ import annotations

import random
from collections import defaultdict
from statistics import median

from crc_model.io import read_rows

FEATURES = (
    "opportunity",
    "medicare_access",
    "provider_reach",
    "commercial_mix",
    "followup_readiness",
    "evidence",
)


def load_state_features(path: str) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for raw in read_rows(path):
        rows.append(
            {
                "state_abbr": raw["state_abbr"],
                "state_name": raw["state_name"],
                "reliability_flag": raw["reliability_flag"],
                **{feature: float(raw[feature]) for feature in FEATURES},
            }
        )
    return rows


def rank_states(
    rows: list[dict[str, object]], weights: dict[str, float]
) -> list[dict[str, object]]:
    ranked = []
    for row in rows:
        if row["reliability_flag"] != "RELIABLE":
            continue
        score = sum(float(row[name]) * weights[name] for name in FEATURES)
        ranked.append({**row, "score": score})
    ranked.sort(key=lambda row: (-float(row["score"]), str(row["state_abbr"])))
    return [{**row, "rank": index} for index, row in enumerate(ranked, 1)]


def ranking_stability(
    rows: list[dict[str, object]],
    base_weights: dict[str, float],
    draws: int = 5_000,
    seed: int = 20260728,
    concentration: float = 120.0,
) -> list[dict[str, object]]:
    rng = random.Random(seed)
    ranks: dict[str, list[int]] = defaultdict(list)
    top5: dict[str, int] = defaultdict(int)
    for _ in range(draws):
        gamma = {
            name: rng.gammavariate(base_weights[name] * concentration, 1.0) for name in FEATURES
        }
        total = sum(gamma.values())
        weights = {name: gamma[name] / total for name in FEATURES}
        ranked = rank_states(rows, weights)
        for row in ranked:
            state = str(row["state_abbr"])
            rank = int(row["rank"])
            ranks[state].append(rank)
            if rank <= 5:
                top5[state] += 1
    result = []
    for state, state_ranks in ranks.items():
        result.append(
            {
                "state_abbr": state,
                "top5_inclusion_frequency": top5[state] / draws,
                "median_rank": median(state_ranks),
                "min_rank": min(state_ranks),
                "max_rank": max(state_ranks),
                "draws": draws,
                "seed": seed,
                "interpretation": "weight-perturbation frequency; not probability of being truly best",
            }
        )
    return sorted(
        result, key=lambda row: (-float(row["top5_inclusion_frequency"]), row["median_rank"])
    )
