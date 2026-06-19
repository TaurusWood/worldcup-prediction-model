"""Hybrid Calibration Sweep — find the optimal odds/elo blend.

Runs alpha from 0.0 (pure elo) to 1.0 (pure odds) in 0.1 steps and
computes Brier / Accuracy / Upset Recall-Precision at each point.

This is a DIAGNOSTIC tool, not a production model.  Its job is to
answer: "Should 1X2 probabilities come from odds, elo, or a blend?"
"""

from copy import deepcopy
from typing import List

from wcpm.data.schema import MatchRecord
from wcpm.data.io import compute_upset_risk
from wcpm.models.hybrid import HybridModel
from wcpm.evaluation.metrics import brier_score, accuracy_1x2, upset_recall, upset_precision

_ACTUAL_UPSET_LABELS = {"major_upset", "upset"}


def alpha_sweep(
    records: List[MatchRecord],
    steps: int = 11,
    upset_threshold: float = 0.25,
) -> List[dict]:
    """Run hybrid model at alpha = 0.0, 0.1, ..., 1.0.

    Returns one dict per alpha with all metrics + a flag indicating whether
    this alpha beats the pure-odds baseline.
    """
    results: List[dict] = []
    odds_baseline = None  # capture alpha=1.0 metrics for comparison

    for i in range(steps):
        alpha = round(i / (steps - 1), 2) if steps > 1 else 0.0
        clone = deepcopy(records)

        model = HybridModel(alpha=alpha)
        model.predict(clone)

        # Collect
        actual_results: List[str] = []
        probs: List[tuple] = []
        upset_flags: List[bool] = []
        upset_risks: List[float] = []

        for r in clone:
            if r.actual_result is None:
                continue
            actual_results.append(r.actual_result)
            probs.append((r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0))
            upset_flags.append(r.upset_label in _ACTUAL_UPSET_LABELS)
            upset_risks.append(
                compute_upset_risk(r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0)
            )

        if not actual_results:
            continue

        brier = brier_score(actual_results, probs)
        acc = accuracy_1x2(actual_results, probs)
        recall = upset_recall(upset_flags, upset_risks, upset_threshold)
        precision = upset_precision(upset_flags, upset_risks, upset_threshold)

        row = {
            "alpha": alpha,
            "brier": round(brier, 4),
            "accuracy": round(acc, 4),
            "upset_recall": round(recall, 4),
            "upset_precision": round(precision, 4),
        }

        if alpha == 1.0:
            odds_baseline = row

        results.append(row)

    # Mark which alphas beat pure-odds on Brier (lower is better)
    if odds_baseline:
        for row in results:
            row["beats_odds_brier"] = row["brier"] < odds_baseline["brier"]
            row["beats_odds_upset"] = row["upset_recall"] >= odds_baseline["upset_recall"]

    return results


def find_best(results: List[dict], metric: str, lower_is_better: bool = True) -> dict:
    """Return the row with the best value for *metric*."""
    if not results:
        return {}
    reverse = not lower_is_better
    return max(results, key=lambda r: (r.get(metric, 0),) if reverse else (-r.get(metric, 0),))


def format_sweep(results: List[dict]) -> str:
    """Render the alpha sweep as a formatted table."""
    lines: List[str] = []
    headers = ["alpha", "brier", "accuracy", "upset_recall", "upset_precision", "notes"]

    lines.append("  " + "  ".join(f"{h:>14}" for h in headers))
    lines.append("  " + "  ".join("-" * 14 for _ in headers))

    best_brier = find_best(results, "brier")
    best_upset = find_best(results, "upset_recall")

    for row in results:
        notes = ""
        if row["alpha"] == 1.00:
            notes = "← pure odds"
        elif row["alpha"] == 0.00:
            notes = "← pure elo"
        if row is best_brier:
            notes = notes.strip() + " ★brier" if notes else "★brier"
        if row is best_upset:
            notes = notes.strip() + " ★upset" if notes else "★upset"

        lines.append(
            f"  {row['alpha']:>14.2f}  {row['brier']:>14.4f}  {row['accuracy']:>14.4f}  "
            f"{row['upset_recall']:>14.4f}  {row['upset_precision']:>14.4f}  {notes:>16}"
        )

    lines.append("")
    lines.append("  ★brier = best (lowest) Brier Score")
    lines.append("  ★upset = best (highest) Upset Recall")
    return "\n".join(lines)
