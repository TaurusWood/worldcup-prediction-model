"""Tests for evaluation metrics."""

import math
import pytest

from wcpm.evaluation.metrics import (
    brier_score,
    accuracy_1x2,
    upset_recall,
    upset_precision,
    assign_upset_label,
)


# ------------------------------------------------------------------
# Brier Score
# ------------------------------------------------------------------

def test_brier_score_perfect():
    """All predictions are 100% correct → Brier = 0."""
    results = ["a_win", "draw", "b_win"]
    probs = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
    assert math.isclose(brier_score(results, probs), 0.0, abs_tol=1e-12)


def test_brier_score_worst():
    """All predictions are 0% on correct outcome → Brier = 2."""
    results = ["a_win", "draw", "b_win"]
    # Predict 100% on the wrong outcome
    probs = [(0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]
    assert math.isclose(brier_score(results, probs), 2.0, abs_tol=1e-12)


def test_brier_score_half_wrong():
    result = brier_score(
        ["a_win", "draw"],
        [(1.0, 0.0, 0.0), (0.0, 0.0, 1.0)],  # first perfect, second worst
    )
    assert math.isclose(result, 1.0, abs_tol=1e-12)


def test_brier_score_uniform():
    """Uniform (1/3, 1/3, 1/3) predictions."""
    # For any outcome: (1-1/3)^2 + (0-1/3)^2 + (0-1/3)^2 = 4/9+1/9+1/9 = 6/9 = 2/3
    result = brier_score(
        ["a_win", "draw", "b_win"],
        [(1 / 3, 1 / 3, 1 / 3)] * 3,
    )
    assert math.isclose(result, 2 / 3, abs_tol=1e-12)


def test_brier_score_length_mismatch_raises():
    with pytest.raises(ValueError):
        brier_score(["a_win"], [(0.5, 0.3, 0.2), (0.4, 0.3, 0.3)])


def test_brier_score_unknown_result_raises():
    with pytest.raises(ValueError, match="Unknown"):
        brier_score(["unknown"], [(0.5, 0.3, 0.2)])


# ------------------------------------------------------------------
# Accuracy (1X2)
# ------------------------------------------------------------------

def test_accuracy_all_correct():
    probs = [(0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.1, 0.8)]
    assert accuracy_1x2(["a_win", "draw", "b_win"], probs) == 1.0


def test_accuracy_all_wrong():
    probs = [(0.1, 0.8, 0.1), (0.1, 0.1, 0.8), (0.8, 0.1, 0.1)]
    assert accuracy_1x2(["a_win", "draw", "b_win"], probs) == 0.0


def test_accuracy_half():
    probs = [(0.8, 0.1, 0.1), (0.1, 0.8, 0.1)]
    assert accuracy_1x2(["a_win", "a_win"], probs) == 0.5


# ------------------------------------------------------------------
# Upset Recall & Precision
# ------------------------------------------------------------------

def test_upset_recall_perfect():
    actual = [True, True, False]
    risks = [0.8, 0.6, 0.2]
    assert upset_recall(actual, risks, threshold=0.4) == 1.0


def test_upset_recall_zero():
    actual = [True, True, False]
    risks = [0.1, 0.2, 0.3]
    assert upset_recall(actual, risks, threshold=0.4) == 0.0


def test_upset_recall_no_actual_upsets():
    actual = [False, False, False]
    risks = [0.5, 0.6, 0.7]
    assert upset_recall(actual, risks, threshold=0.4) == 0.0


def test_upset_precision_perfect():
    actual = [True, False, False]
    risks = [0.8, 0.2, 0.1]
    assert upset_precision(actual, risks, threshold=0.4) == 1.0


def test_upset_precision_no_predictions():
    actual = [True, False]
    risks = [0.3, 0.2]
    assert upset_precision(actual, risks, threshold=0.4) == 0.0


# ------------------------------------------------------------------
# assign_upset_label
# ------------------------------------------------------------------

def test_assign_major_upset():
    """Favorite prob >= 70% and loses → major_upset."""
    # A is favorite at 75%, loses to B
    assert assign_upset_label(0.75, 0.15, 0.10, "b_win") == "major_upset"


def test_assign_upset_favorite_draws():
    """Favorite prob >= 60% and draws → upset."""
    assert assign_upset_label(0.65, 0.20, 0.15, "draw") == "upset"


def test_assign_upset_favorite_loses_below_70():
    """Favorite prob 60-70% and loses → upset (not major)."""
    assert assign_upset_label(0.62, 0.20, 0.18, "b_win") == "upset"


def test_assign_expected_favorite_wins():
    assert assign_upset_label(0.75, 0.15, 0.10, "a_win") == "expected"


def test_assign_expected_not_favorite():
    """No strong favorite (< 60%) → expected regardless of result."""
    assert assign_upset_label(0.40, 0.35, 0.25, "b_win") == "expected"


def test_assign_near_upset():
    """Favorite prob >= 60%, won by exactly 1 goal → near_upset."""
    assert assign_upset_label(0.65, 0.20, 0.15, "a_win", 2, 1) == "near_upset"


def test_assign_expected_favorite_wins_by_2():
    """Favorite prob >= 60%, won by 2 goals → expected."""
    assert assign_upset_label(0.65, 0.20, 0.15, "a_win", 2, 0) == "expected"


def test_assign_near_upset_no_goals_fallback():
    """If goals not provided, near_upset falls back to expected."""
    assert assign_upset_label(0.65, 0.20, 0.15, "a_win") == "expected"


def test_assign_upset_b_is_favorite():
    """When B is the favorite (higher prob, >= 60%) and loses → upset."""
    # B has 65% implied prob → favorite; A wins → upset
    assert assign_upset_label(0.22, 0.13, 0.65, "a_win", 1, 0) == "upset"


def test_assign_no_upset_when_no_clear_favorite():
    """No team has >= 60% → expected regardless of result."""
    assert assign_upset_label(0.40, 0.25, 0.35, "a_win") == "expected"


# ------------------------------------------------------------------
# compute_upset_risk
# ------------------------------------------------------------------

from wcpm.data.io import compute_upset_risk


def test_upset_risk_clear_favorite():
    """Favorite at 75% → upset_risk = 25%."""
    assert math.isclose(compute_upset_risk(0.75, 0.15, 0.10), 0.25, rel_tol=1e-10)


def test_upset_risk_b_is_favorite():
    """B is favorite at 65% → upset_risk = 35%."""
    assert math.isclose(compute_upset_risk(0.20, 0.15, 0.65), 0.35, rel_tol=1e-10)


def test_upset_risk_no_clear_favorite():
    """No team >= 60% → upset_risk = 0 (too balanced for meaningful upset)."""
    assert compute_upset_risk(0.45, 0.10, 0.45) == 0.0


def test_upset_risk_at_threshold():
    """Exactly at 60% threshold → upset_risk is computed."""
    assert math.isclose(compute_upset_risk(0.60, 0.20, 0.20), 0.40, rel_tol=1e-10)


def test_upset_risk_below_threshold():
    """59.9% → just below threshold, returns 0."""
    assert compute_upset_risk(0.599, 0.20, 0.201) == 0.0


def test_upset_risk_draw_not_considered():
    """Draw probability should not affect favorite identification."""
    # A has 50%, B has 20%, Draw has 30%. Fav is A (50%), below threshold.
    assert compute_upset_risk(0.50, 0.30, 0.20) == 0.0
