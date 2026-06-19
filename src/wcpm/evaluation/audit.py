"""Upset Error Audit — diagnose WHERE a model misses upsets.

Produces two artifacts:
1. Per-match comparison CSV  (odds vs elo-poisson, every match)
2. Aggregate summary table   (missed / flagged / false-positive breakdown)

This is a diagnostic tool, NOT a model improvement.  Its job is to answer:
- Which upsets did both models miss?
- Which did odds catch but elo-poisson miss?
- Does elo-poisson systematically underestimate draws?
- What is the Top-3 score hit rate vs a naive baseline?
"""

# Static naive baseline: the 3 most common World Cup scores.
NAIVE_TOP_SCORES = frozenset({"1-0", "1-1", "2-0"})

import csv
from copy import deepcopy
from pathlib import Path
from typing import List

from wcpm.data.schema import MatchRecord
from wcpm.data.io import compute_upset_risk
from wcpm.models.baseline_odds import BaselineOdds
from wcpm.models.elo_poisson import EloPoisson

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_FAVORITE_THRESHOLD = 0.60
_UPSET_THRESHOLD = 0.25
_AUDIT_COLUMNS = [
    "match_id", "team_a", "team_b", "elo_diff",
    "actual_result", "actual_score", "upset_label",
    "odds_p_a", "odds_p_draw", "odds_p_b", "odds_upset_risk", "odds_flagged",
    "elo_p_a", "elo_p_draw", "elo_p_b", "elo_upset_risk", "elo_flagged",
    "odds_correct", "elo_correct", "elo_score_hit",
]


# ---------------------------------------------------------------------------
# Per-match audit
# ---------------------------------------------------------------------------

def _model_flagged(upset_risk: float, threshold: float = _UPSET_THRESHOLD) -> bool:
    return bool(upset_risk >= threshold)


def _model_correct(p_a: float, p_draw: float, p_b: float, actual: str) -> bool:
    pred = max(("a_win", p_a), ("draw", p_draw), ("b_win", p_b), key=lambda x: x[1])[0]
    return bool(pred == actual)


def _score_hit(record: MatchRecord) -> bool:
    """Did the actual score match one of elo's top_score_1/2/3?"""
    if record.actual_goals_a is None or record.actual_goals_b is None:
        return False
    actual = f"{record.actual_goals_a}-{record.actual_goals_b}"
    return bool(actual in (record.top_score_1, record.top_score_2, record.top_score_3))


def run_audit(records: List[MatchRecord]) -> List[dict]:
    """Run both models and return per-match audit rows.

    Input records are NOT mutated (deepcopy used internally).
    """
    odds_model = BaselineOdds()
    elo_model = EloPoisson()

    odds_records = deepcopy(records)
    elo_records = deepcopy(records)

    odds_model.predict(odds_records)
    elo_model.predict(elo_records)

    rows: List[dict] = []
    for orig, o, e in zip(records, odds_records, elo_records):
        o_risk = compute_upset_risk(o.p_a_win or 0, o.p_draw or 0, o.p_b_win or 0)
        e_risk = compute_upset_risk(e.p_a_win or 0, e.p_draw or 0, e.p_b_win or 0)

        actual_score = ""
        if orig.actual_goals_a is not None and orig.actual_goals_b is not None:
            actual_score = f"{orig.actual_goals_a}-{orig.actual_goals_b}"

        rows.append({
            "match_id": orig.match_id,
            "team_a": orig.team_a,
            "team_b": orig.team_b,
            "elo_diff": orig.elo_diff or 0,
            "actual_result": orig.actual_result or "",
            "actual_score": actual_score,
            "upset_label": orig.upset_label or "",
            "odds_p_a": round(o.p_a_win or 0, 4),
            "odds_p_draw": round(o.p_draw or 0, 4),
            "odds_p_b": round(o.p_b_win or 0, 4),
            "odds_upset_risk": round(o_risk, 4),
            "odds_flagged": _model_flagged(o_risk),
            "elo_p_a": round(e.p_a_win or 0, 4),
            "elo_p_draw": round(e.p_draw or 0, 4),
            "elo_p_b": round(e.p_b_win or 0, 4),
            "elo_upset_risk": round(e_risk, 4),
            "elo_flagged": _model_flagged(e_risk),
            "odds_correct": _model_correct(
                o.p_a_win or 0, o.p_draw or 0, o.p_b_win or 0, orig.actual_result or ""
            ),
            "elo_correct": _model_correct(
                e.p_a_win or 0, e.p_draw or 0, e.p_b_win or 0, orig.actual_result or ""
            ),
            "elo_score_hit": _score_hit(e),
        })
    return rows


def write_audit_csv(rows: List[dict], path: str | Path) -> None:
    """Write per-match audit rows to CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=_AUDIT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Aggregate summary
# ---------------------------------------------------------------------------

def summarize(rows: List[dict]) -> dict:
    """Compute aggregate audit statistics."""
    total = len(rows)
    actual_upsets = [r for r in rows if r["upset_label"] in ("major_upset", "upset")]
    n_upsets = len(actual_upsets)

    # Per-model counts
    def _counts(model_prefix: str):
        flagged = sum(1 for r in rows if r[f"{model_prefix}_flagged"])
        tp = sum(1 for r in actual_upsets if r[f"{model_prefix}_flagged"])
        fp = sum(1 for r in rows
                 if r[f"{model_prefix}_flagged"] and r["upset_label"] not in ("major_upset", "upset"))
        fn = n_upsets - tp  # missed
        correct = sum(1 for r in rows if r[f"{model_prefix}_correct"])
        return flagged, tp, fp, fn, correct

    o_flag, o_tp, o_fp, o_fn, o_correct = _counts("odds")
    e_flag, e_tp, e_fp, e_fn, e_correct = _counts("elo")

    # Both missed
    both_missed = sum(
        1 for r in actual_upsets
        if not r["odds_flagged"] and not r["elo_flagged"]
    )
    # Odds caught, elo missed
    odds_caught_elo_missed = sum(
        1 for r in actual_upsets
        if r["odds_flagged"] and not r["elo_flagged"]
    )
    # Elo caught, odds missed
    elo_caught_odds_missed = sum(
        1 for r in actual_upsets
        if not r["odds_flagged"] and r["elo_flagged"]
    )

    # Draw probability comparison
    actual_draws = [r for r in rows if r["actual_result"] == "draw"]
    draws_odds_avg_p = (
        sum(r["odds_p_draw"] for r in actual_draws) / len(actual_draws)
        if actual_draws else 0
    )
    draws_elo_avg_p = (
        sum(r["elo_p_draw"] for r in actual_draws) / len(actual_draws)
        if actual_draws else 0
    )

    # All matches avg draw prob
    all_odds_avg_draw = sum(r["odds_p_draw"] for r in rows) / total
    all_elo_avg_draw = sum(r["elo_p_draw"] for r in rows) / total

    # Top-3 score hit rate (elo only)
    score_hits = sum(1 for r in rows if r["elo_score_hit"])
    score_total = sum(1 for r in rows
                      if r["actual_result"] != "")  # rows with actual results

    # Naive score baseline
    naive_hits = sum(
        1 for r in rows
        if f"{r['actual_result']}" not in ("", None)
        and _actual_score_in_naive(r)
    )

    return {
        "total": total,
        "n_upsets": n_upsets,
        "upset_labels": _label_distribution(rows),
        "odds": {
            "flagged": o_flag, "tp": o_tp, "fp": o_fp, "fn": o_fn,
            "recall": round(o_tp / n_upsets, 4) if n_upsets else 0,
            "precision": round(o_tp / o_flag, 4) if o_flag else 0,
            "accuracy": round(o_correct / total, 4),
        },
        "elo": {
            "flagged": e_flag, "tp": e_tp, "fp": e_fp, "fn": e_fn,
            "recall": round(e_tp / n_upsets, 4) if n_upsets else 0,
            "precision": round(e_tp / e_flag, 4) if e_flag else 0,
            "accuracy": round(e_correct / total, 4),
        },
        "both_missed": both_missed,
        "odds_caught_elo_missed": odds_caught_elo_missed,
        "elo_caught_odds_missed": elo_caught_odds_missed,
        "draw_comparison": {
            "actual_draws": len(actual_draws),
            "odds_avg_p_draw_on_draws": round(draws_odds_avg_p, 4),
            "elo_avg_p_draw_on_draws": round(draws_elo_avg_p, 4),
            "all_odds_avg_draw": round(all_odds_avg_draw, 4),
            "all_elo_avg_draw": round(all_elo_avg_draw, 4),
        },
        "elo_score_hit_rate": round(score_hits / score_total, 4) if score_total else 0,
        "naive_score_hit_rate": round(naive_hits / score_total, 4) if score_total else 0,
    }


def _label_distribution(rows: List[dict]) -> dict:
    dist: dict = {}
    for r in rows:
        lbl = r["upset_label"]
        dist[lbl] = dist.get(lbl, 0) + 1
    return dist


def _actual_score_in_naive(row: dict) -> bool:
    """Check if actual score is in the naive top-scores set."""
    return row.get("actual_score", "") in NAIVE_TOP_SCORES


# ---------------------------------------------------------------------------
# Formatted output
# ---------------------------------------------------------------------------

def format_summary(stats: dict) -> str:
    """Render aggregate audit statistics as plain text."""
    lines: List[str] = []
    o = stats["odds"]
    e = stats["elo"]
    dc = stats["draw_comparison"]

    lines.append("═" * 56)
    lines.append("  Upset Error Audit — Aggregate Summary")
    lines.append("═" * 56)
    lines.append(f"  Matches: {stats['total']}  |  "
                 f"Actual upsets: {stats['n_upsets']}  "
                 f"{stats['upset_labels']}")
    lines.append("")

    # Head-to-head
    lines.append("  ── Upset Detection ─────────────────────────────")
    lines.append(f"  {'':>24} {'odds':>12} {'elo-poisson':>14}")
    lines.append(f"  {'Flagged (risk≥0.25)':>24} {o['flagged']:>12} {e['flagged']:>14}")
    lines.append(f"  {'True positives':>24} {o['tp']:>12} {e['tp']:>14}")
    lines.append(f"  {'False positives':>24} {o['fp']:>12} {e['fp']:>14}")
    lines.append(f"  {'Missed (FN)':>24} {o['fn']:>12} {e['fn']:>14}")
    lines.append(f"  {'Recall':>24} {o['recall']:>12.4f} {e['recall']:>14.4f}")
    lines.append(f"  {'Precision':>24} {o['precision']:>12.4f} {e['precision']:>14.4f}")
    lines.append("")

    # Gap analysis
    lines.append("  ── Gap Analysis ─────────────────────────────────")
    lines.append(f"  Both missed:      {stats['both_missed']}")
    lines.append(f"  Odds caught, Elo missed: {stats['odds_caught_elo_missed']}")
    lines.append(f"  Elo caught, Odds missed: {stats['elo_caught_odds_missed']}")
    lines.append("")

    # Draw analysis
    lines.append("  ── Draw Probability ────────────────────────────")
    lines.append(f"  Actual draws in dataset: {dc['actual_draws']}")
    lines.append(f"  {'':>30} {'odds':>10} {'elo':>10}")
    lines.append(f"  {'Avg P(draw) on draws':>30} {dc['odds_avg_p_draw_on_draws']:>10.4f} {dc['elo_avg_p_draw_on_draws']:>10.4f}")
    lines.append(f"  {'Avg P(draw) all matches':>30} {dc['all_odds_avg_draw']:>10.4f} {dc['all_elo_avg_draw']:>10.4f}")
    lines.append("")

    # Score hit rate
    lines.append("  ── Score Prediction ────────────────────────────")
    lines.append(f"  EloPoisson Top-3 hit rate:   {stats['elo_score_hit_rate']:.4f}")
    lines.append(f"  Naive (1-0,1-1,2-0) rate:    {stats['naive_score_hit_rate']:.4f}")
    elo_lift = stats['elo_score_hit_rate'] - stats['naive_score_hit_rate']
    lines.append(f"  EloPoisson lift over naive:   {elo_lift:+.4f}")
    lines.append("")

    # Accuracy
    lines.append("  ── Overall Accuracy ─────────────────────────────")
    lines.append(f"  Odds 1X2 accuracy:       {o['accuracy']:.4f}")
    lines.append(f"  EloPoisson 1X2 accuracy: {e['accuracy']:.4f}")
    lines.append("═" * 56)

    return "\n".join(lines)
