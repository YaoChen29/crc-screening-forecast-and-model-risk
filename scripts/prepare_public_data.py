from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

COUNT_COLUMNS = {
    "state_fips",
    "_STATE",
    "age_group",
    "census_population_2024",
    "census_population_45_75",
    "unweighted_cohort_n",
    "unweighted_outcome_n",
    "unweighted_gap_n",
    "unweighted_outcome_missing_n",
    "age_segments_with_brfss",
    "reliable_age_segments",
    "screening_gap_population_base",
    "screening_gap_population_lcl",
    "screening_gap_population_ucl",
    "rank_eligible",
}

RATE_COLUMNS = {
    "outcome_missing_rate",
    "gap_rate",
    "gap_se",
    "gap_lcl",
    "gap_ucl",
    "gap_rse",
    "gap_ci_width",
    "provider_reachable_rate",
    "provider_reachable_se",
    "provider_reachable_lcl",
    "provider_reachable_ucl",
}


def number(value: str) -> str:
    value = value.strip().replace(",", "")
    return value


def normalize(value: str, column: str) -> str:
    if not value.strip():
        return ""
    cleaned = number(value)
    if column in RATE_COLUMNS:
        return f"{float(cleaned.rstrip('%')) / (100 if cleaned.endswith('%') else 1):.12g}"
    if column in COUNT_COLUMNS:
        return str(int(round(float(cleaned))))
    return value.strip()


def clean_csv(source: Path, output: Path) -> list[dict[str, str]]:
    with source.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    cleaned = [{key: normalize(value or "", key) for key, value in row.items()} for row in rows]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(cleaned[0]))
        writer.writeheader()
        writer.writerows(cleaned)
    return cleaned


def ranking_features(
    age_rows: list[dict[str, str]],
    total_rows: list[dict[str, str]],
    cms_path: Path,
    output: Path,
) -> None:
    age_gap = defaultdict(lambda: {"commercial": 0.0, "medicare": 0.0})
    for row in age_rows:
        if not row["screening_gap_population_base"]:
            continue
        gap = float(row["screening_gap_population_base"])
        bucket = "medicare" if row["age_segment"] == "65-75" else "commercial"
        age_gap[row["state_abbr"]][bucket] += gap

    cms_services = defaultdict(float)
    with cms_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["Rndrng_Prvdr_Geo_Lvl"] == "State":
                cms_services[row["Rndrng_Prvdr_Geo_Desc"]] += float(number(row["Tot_Srvcs"]))

    max_gap = max(
        float(row["screening_gap_population_base"])
        for row in total_rows
        if row["screening_gap_population_base"]
    )
    readiness = {}
    for row in total_rows:
        if row["screening_gap_population_base"]:
            gap = float(row["screening_gap_population_base"])
            readiness[row["state_abbr"]] = cms_services[row["state_name"]] / gap * 1000
    max_readiness = max(readiness.values())

    features = []
    for row in total_rows:
        gap_text = row["screening_gap_population_base"]
        gap = float(gap_text) if gap_text else 0.0
        segments = age_gap[row["state_abbr"]]
        segment_total = segments["commercial"] + segments["medicare"]
        medicare = segments["medicare"] / segment_total if segment_total else 0.0
        provider = float(row["provider_reachable_rate"]) if row["provider_reachable_rate"] else 0.0
        followup = readiness.get(row["state_abbr"], 0.0)
        reliable = row["reliability_flag"]
        features.append(
            {
                "state_abbr": row["state_abbr"],
                "state_name": row["state_name"],
                "reliability_flag": reliable,
                "opportunity": gap / max_gap * 100,
                "medicare_access": medicare * 100,
                "provider_reach": provider * 100,
                "commercial_mix": (1 - medicare) * 100 if segment_total else 0.0,
                "followup_readiness": followup / max_readiness * 100,
                "evidence": 100 if reliable == "RELIABLE" else 0,
            }
        )
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(features[0]))
        writer.writeheader()
        writer.writerows(features)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-age", type=Path, required=True)
    parser.add_argument("--state-total", type=Path, required=True)
    parser.add_argument("--cms", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    age = clean_csv(args.state_age, args.output_dir / "state_age_funnel_2024.csv")
    total = clean_csv(args.state_total, args.output_dir / "state_total_funnel_2024.csv")
    ranking_features(age, total, args.cms, args.output_dir / "state_ranking_features.csv")


if __name__ == "__main__":
    main()
