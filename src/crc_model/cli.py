from __future__ import annotations

import argparse
from pathlib import Path

from crc_model.benchmark import run_benchmark
from crc_model.config import load_config
from crc_model.download import download_all
from crc_model.forecast import run_forecast
from crc_model.io import write_json, write_rows
from crc_model.ranking import load_state_features, rank_states, ranking_stability
from crc_model.simulation import simulate
from crc_model.svg import fan_chart, forecast_chart
from crc_model.validation import validate

DEFAULT_CONFIG = "configs/scenarios.yaml"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="crc-model")
    sub = parser.add_subparsers(dest="command", required=True)
    forecast = sub.add_parser("forecast")
    forecast.add_argument("--config", default=DEFAULT_CONFIG)
    simulation = sub.add_parser("simulate")
    simulation.add_argument("--config", default=DEFAULT_CONFIG)
    simulation.add_argument("--draws", type=int, default=10_000)
    simulation.add_argument("--seed", type=int, default=20260728)
    ranking = sub.add_parser("rank")
    ranking.add_argument("--config", default=DEFAULT_CONFIG)
    ranking.add_argument("--draws", type=int, default=5_000)
    ranking.add_argument("--seed", type=int, default=20260728)
    benchmark = sub.add_parser("benchmark")
    benchmark.add_argument("--data", required=True)
    sub.add_parser("validate").add_argument("--config", default=DEFAULT_CONFIG)
    sub.add_parser("download")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    root = Path.cwd()
    if args.command == "download":
        manifest = download_all(root)
        print(f"Downloaded and checksummed {len(manifest)} official files")
        return
    if args.command == "benchmark":
        payload = run_benchmark(args.data)
        print(f"Benchmark complete: {payload['rows']:,} valid outcomes")
        return
    config = load_config(args.config)
    if args.command == "forecast":
        rows = run_forecast(config)
        write_rows(root / "results/tables/forecast.csv", rows)
        forecast_chart(rows, root / "results/figures/forecast.svg")
        checks = validate(config, root)
        write_rows(root / "results/tables/validation.csv", checks)
        failed = [check for check in checks if check["status"] != "PASS"]
        if failed:
            raise SystemExit(f"Validation failed: {[check['check'] for check in failed]}")
        print("Forecast and validation complete")
    elif args.command == "simulate":
        rows = simulate(config, draws=args.draws, seed=args.seed)
        write_rows(root / "results/tables/simulation_percentiles.csv", rows)
        fan_chart(rows, root / "results/figures/forecast_fan_chart.svg")
        print(f"Simulation complete: {args.draws:,} draws, seed={args.seed}")
    elif args.command == "rank":
        features = load_state_features(str(root / "data/processed/state_ranking_features.csv"))
        ranked = rank_states(features, config["ranking_weights"])
        stability = ranking_stability(features, config["ranking_weights"], args.draws, args.seed)
        write_rows(root / "results/tables/state_ranking.csv", ranked)
        write_rows(root / "results/tables/ranking_stability.csv", stability)
        print(f"Ranking stability complete: {args.draws:,} perturbations")
    elif args.command == "validate":
        checks = validate(config, root)
        write_json(root / "results/tables/validation.json", checks)
        if any(check["status"] != "PASS" for check in checks):
            raise SystemExit(1)
        print(f"Validation complete: {len(checks)} checks passed")


if __name__ == "__main__":
    main()
