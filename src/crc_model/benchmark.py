from __future__ import annotations

import json
from pathlib import Path

from crc_model.brfss import (
    TRAINING_FEATURES,
    assert_no_leakage,
    cohort_controls,
    derive_cohort,
    read_xpt,
)


def run_benchmark(
    data_path: str, output_path: str = "results/tables/benchmark_metrics.json"
) -> dict:
    try:
        import numpy as np
        from sklearn.calibration import calibration_curve
        from sklearn.ensemble import HistGradientBoostingClassifier
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import (
            average_precision_score,
            brier_score_loss,
            log_loss,
            roc_auc_score,
        )
        from sklearn.model_selection import StratifiedGroupKFold
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        raise RuntimeError("Install benchmark extras: pip install -e '.[benchmark]'") from exc

    frame, _ = read_xpt(data_path)
    cohort = derive_cohort(frame)
    valid = cohort[cohort["screening_gap"].notna()].copy()
    assert_no_leakage(TRAINING_FEATURES)
    x = valid[TRAINING_FEATURES]
    y = valid["screening_gap"].astype(int)
    groups = valid["_STATE"].astype(int)
    weights = valid["_LLCPWT"].astype(float)

    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=20260728)
    models = {
        "regularized_logistic": make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LogisticRegression(C=1.0, max_iter=1000, random_state=20260728),
        ),
        "fixed_hist_gradient_boosting": make_pipeline(
            SimpleImputer(strategy="median"),
            HistGradientBoostingClassifier(
                max_iter=150,
                learning_rate=0.05,
                max_leaf_nodes=15,
                l2_regularization=1.0,
                random_state=20260728,
            ),
        ),
    }
    predictions = {"prevalence_only": np.zeros(len(valid))}
    predictions.update({name: np.zeros(len(valid)) for name in models})
    fold_assignments = np.zeros(len(valid), dtype=int)

    for fold, (train, test) in enumerate(splitter.split(x, y, groups), 1):
        if set(groups.iloc[train]).intersection(groups.iloc[test]):
            raise AssertionError("A state appears in both train and test")
        fold_assignments[test] = fold
        baseline = np.average(y.iloc[train], weights=weights.iloc[train])
        predictions["prevalence_only"][test] = baseline
        for name, model in models.items():
            model.fit(
                x.iloc[train],
                y.iloc[train],
                **{"logisticregression__sample_weight": weights.iloc[train]}
                if name == "regularized_logistic"
                else {"histgradientboostingclassifier__sample_weight": weights.iloc[train]},
            )
            predictions[name][test] = model.predict_proba(x.iloc[test])[:, 1]

    metrics = {}
    for name, prediction in predictions.items():
        prob_true, prob_pred = calibration_curve(y, prediction, n_bins=10, strategy="quantile")
        metrics[name] = {
            "weighted_roc_auc": roc_auc_score(y, prediction, sample_weight=weights),
            "weighted_pr_auc": average_precision_score(y, prediction, sample_weight=weights),
            "weighted_brier": brier_score_loss(y, prediction, sample_weight=weights),
            "weighted_log_loss": log_loss(y, prediction, sample_weight=weights),
            "calibration": [
                {"predicted": float(p), "observed": float(o)}
                for p, o in zip(prob_pred, prob_true, strict=True)
            ],
        }
    subgroup_performance = {}
    subgroup_definitions = {
        "age": valid["_AGE80"].map(
            lambda age: "45-49" if age <= 49 else ("50-64" if age <= 64 else "65-75")
        ),
        "race": valid["_RACEGR3"].fillna(9).astype(int).astype(str),
        "sex": valid["SEXVAR"].fillna(9).astype(int).astype(str),
    }
    for group_name, labels in subgroup_definitions.items():
        subgroup_performance[group_name] = {}
        for label in sorted(labels.unique()):
            mask = labels.eq(label).to_numpy()
            if mask.sum() < 100 or len(set(y.to_numpy()[mask])) < 2:
                continue
            subgroup_performance[group_name][label] = {
                model: {
                    "n": int(mask.sum()),
                    "weighted_roc_auc": roc_auc_score(
                        y.to_numpy()[mask], prediction[mask], sample_weight=weights.to_numpy()[mask]
                    ),
                    "weighted_brier": brier_score_loss(
                        y.to_numpy()[mask], prediction[mask], sample_weight=weights.to_numpy()[mask]
                    ),
                }
                for model, prediction in predictions.items()
            }
    payload = {
        "research_question": "Do access-related variables improve out-of-state prediction of CRC screening gaps beyond a prevalence-only baseline?",
        "rows": len(valid),
        "data_controls": cohort_controls(frame, cohort),
        "tennessee_valid_outcomes": int(
            cohort.loc[cohort["_STATE"].eq(47), "screening_gap"].notna().sum()
        ),
        "states": int(groups.nunique()),
        "folds": 5,
        "state_grouping_verified": bool((fold_assignments > 0).all()),
        "features": TRAINING_FEATURES,
        "metrics": metrics,
        "subgroup_performance": subgroup_performance,
        "interpretation": "Predictive benchmark only; not causal and not a survey-design prevalence estimate.",
    }
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    figure_output = output.parent.parent / "figures" / "benchmark_calibration.svg"
    figure_output.parent.mkdir(parents=True, exist_ok=True)
    _write_calibration_svg(metrics, figure_output)
    return payload


def _write_calibration_svg(metrics: dict, output: Path) -> None:
    width, height, margin = 640, 520, 72
    colors = {
        "prevalence_only": "#64748b",
        "regularized_logistic": "#1f4d78",
        "fixed_hist_gradient_boosting": "#d95f02",
    }
    scale_x = lambda value: margin + value * (width - 2 * margin)
    scale_y = lambda value: height - margin - value * (height - 2 * margin)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
    svg += '<rect width="100%" height="100%" fill="white"/>'
    svg += '<text x="72" y="36" font-size="22" font-weight="700">Out-of-state calibration</text>'
    svg += f'<line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{margin}" stroke="#cbd5e1" stroke-dasharray="6 6"/>'
    for index, (name, result) in enumerate(metrics.items()):
        points = " ".join(
            f"{scale_x(point['predicted']):.1f},{scale_y(point['observed']):.1f}"
            for point in result["calibration"]
        )
        color = colors[name]
        svg += f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>'
        svg += f'<text x="360" y="{58 + 20 * index}" font-size="13" fill="{color}">{name}</text>'
    svg += f'<line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}" stroke="#334155"/>'
    svg += (
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}" stroke="#334155"/>'
    )
    svg += '<text x="260" y="500" font-size="14">Mean predicted risk</text>'
    svg += '<text x="18" y="290" font-size="14" transform="rotate(-90 18 290)">Observed rate</text></svg>'
    output.write_text(svg, encoding="utf-8")
