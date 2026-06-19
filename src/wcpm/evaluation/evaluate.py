"""Model evaluation pipeline.

Runs one or more models against labeled match data and produces a
comparative metrics table.  This is the bridge from "can predict" to
"can judge prediction quality".
"""

from typing import List, Dict

from wcpm.data.schema import MatchRecord
from wcpm.data.io import compute_upset_risk
from wcpm.evaluation.metrics import (
    brier_score,
    accuracy_1x2,
    upset_recall,
    upset_precision,
)

# Labels that count as an actual upset for recall / precision.
_ACTUAL_UPSET_LABELS = {"major_upset", "upset"}

# Default upset-risk threshold for recall / precision.
_DEFAULT_THRESHOLD = 0.25


def evaluate_model(
    records: List[MatchRecord],
    model_name: str = "model",
    upset_threshold: float = _DEFAULT_THRESHOLD,
) -> dict:
    """Run a model (which must have already called predict()) and compute metrics.

    *records* must have both ``p_*`` (from predict) and label fields filled.
    Returns a dict of metric_name → value, plus the model name.
    """
    actual_results: List[str] = []
    probs: List[tuple] = []
    actual_upset_flags: List[bool] = []
    predicted_upset_risks: List[float] = []

    for r in records:
        if r.actual_result is None:
            continue
        actual_results.append(r.actual_result)
        probs.append((r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0))
        actual_upset_flags.append(r.upset_label in _ACTUAL_UPSET_LABELS)
        predicted_upset_risks.append(
            compute_upset_risk(r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0)
        )

    if not actual_results:
        return {"model": model_name, "error": "no labeled records"}

    return {
        "model": model_name,
        "n": len(actual_results),
        "brier": round(brier_score(actual_results, probs), 4),
        "accuracy": round(accuracy_1x2(actual_results, probs), 4),
        "upset_recall": round(upset_recall(actual_upset_flags, predicted_upset_risks, upset_threshold), 4),
        "upset_precision": round(upset_precision(actual_upset_flags, predicted_upset_risks, upset_threshold), 4),
        "upset_threshold": upset_threshold,
    }


def compare_models(
    records: List[MatchRecord],
    upset_threshold: float = _DEFAULT_THRESHOLD,
) -> dict:
    """Run both Baseline 0 (odds) and Baseline 1 (elo-poisson) on *records*
    and return a side-by-side metrics dict.

    *records* are NOT mutated — each model gets a fresh clone.
    """
    from copy import deepcopy
    from wcpm.models.baseline_odds import BaselineOdds
    from wcpm.models.elo_poisson import EloPoisson

    models = [
        ("odds", BaselineOdds()),
        ("elo-poisson", EloPoisson()),
    ]

    results = {}
    for name, model in models:
        clone = deepcopy(records)
        model.predict(clone)
        results[name] = evaluate_model(clone, model_name=name, upset_threshold=upset_threshold)

    return results


def format_comparison(comparison: dict) -> str:
    """Render a side-by-side metrics table as a plain-text string."""
    lines: List[str] = []
    metrics = ["n", "brier", "accuracy", "upset_recall", "upset_precision"]
    headers = ["metric"] + [m for m in comparison]

    # Header
    lines.append("  " + "  ".join(f"{h:>14}" for h in headers))
    lines.append("  " + "  ".join("-" * 14 for _ in headers))

    for metric in metrics:
        row = [metric]
        for model_name in comparison:
            val = comparison[model_name].get(metric, "-")
            if isinstance(val, float):
                row.append(f"{val:.4f}")
            else:
                row.append(str(val))
        lines.append("  " + "  ".join(f"{c:>14}" for c in row))

    # Footer
    threshold = comparison[list(comparison.keys())[0]].get("upset_threshold", _DEFAULT_THRESHOLD)
    lines.append("")
    lines.append(f"  upset_threshold = {threshold}")

    return "\n".join(lines)
