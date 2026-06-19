"""Tests for alpha sweep calibration."""

import math
import pytest

from wcpm.evaluation.calibration import alpha_sweep, find_best, format_sweep


def test_alpha_sweep_returns_11_rows(wc2022_records):
    results = alpha_sweep(wc2022_records)
    assert len(results) == 11


def test_alpha_sweep_alphas_are_0_to_1(wc2022_records):
    results = alpha_sweep(wc2022_records)
    alphas = [r["alpha"] for r in results]
    assert alphas[0] == 0.0
    assert alphas[-1] == 1.0
    assert alphas[5] == 0.5


def test_alpha_sweep_all_metrics_present(wc2022_records):
    results = alpha_sweep(wc2022_records)
    for row in results:
        assert "alpha" in row
        assert "brier" in row
        assert "accuracy" in row
        assert "upset_recall" in row
        assert "upset_precision" in row


def test_alpha_sweep_brier_in_range(wc2022_records):
    results = alpha_sweep(wc2022_records)
    for row in results:
        assert 0.0 <= row["brier"] <= 2.0


def test_alpha_sweep_accuracy_in_range(wc2022_records):
    results = alpha_sweep(wc2022_records)
    for row in results:
        assert 0.0 <= row["accuracy"] <= 1.0


def test_alpha_sweep_alpha_0_is_elo_alpha_1_is_odds(wc2022_records):
    """alpha=0 and alpha=1 should match the evaluate module results."""
    results = alpha_sweep(wc2022_records)
    alpha_0 = [r for r in results if r["alpha"] == 0.0][0]
    alpha_1 = [r for r in results if r["alpha"] == 1.0][0]
    # Rough sanity: odds should have better upset recall
    assert alpha_1["upset_recall"] > alpha_0["upset_recall"], \
        f"Expected odds recall > elo recall: {alpha_1['upset_recall']} vs {alpha_0['upset_recall']}"


def test_alpha_sweep_does_not_mutate_input(wc2022_records):
    pre = [(r.p_a_win, r.p_draw, r.p_b_win) for r in wc2022_records]
    alpha_sweep(wc2022_records)
    post = [(r.p_a_win, r.p_draw, r.p_b_win) for r in wc2022_records]
    for i, (pre_t, post_t) in enumerate(zip(pre, post)):
        assert pre_t == post_t, f"Record {i} was mutated"


# ------------------------------------------------------------------
# find_best
# ------------------------------------------------------------------

def test_find_best_brier_lower_is_better(wc2022_records):
    results = alpha_sweep(wc2022_records)
    best = find_best(results, "brier", lower_is_better=True)
    # Best brier should be <= pure odds brier
    odds_brier = [r for r in results if r["alpha"] == 1.0][0]["brier"]
    assert best["brier"] <= odds_brier + 0.001


def test_find_best_upset_higher_is_better(wc2022_records):
    results = alpha_sweep(wc2022_records)
    best = find_best(results, "upset_recall", lower_is_better=False)
    # Best recall should be the max across all alphas
    max_recall = max(r["upset_recall"] for r in results)
    assert math.isclose(best["upset_recall"], max_recall)


# ------------------------------------------------------------------
# format_sweep
# ------------------------------------------------------------------

def test_format_sweep_contains_all_alphas(wc2022_records):
    results = alpha_sweep(wc2022_records)
    text = format_sweep(results)
    assert "pure odds" in text
    assert "pure elo" in text
    for a in (0.0, 0.5, 1.0):
        assert f"{a:.2f}" in text


def test_format_sweep_marks_best(wc2022_records):
    results = alpha_sweep(wc2022_records)
    text = format_sweep(results)
    assert "★brier" in text
    assert "★upset" in text
