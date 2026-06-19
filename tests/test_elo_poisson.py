"""Tests for Baseline 1: Elo + Poisson model."""

import math
import pytest

from wcpm.models.elo_poisson import (
    expected_goals,
    score_probability_matrix,
    match_outcomes,
    top_scores,
    EloPoisson,
    DEFAULT_BASE_GOALS,
    DEFAULT_ELO_SCALE,
    DEFAULT_MAX_GOALS,
)
from wcpm.data.schema import MatchRecord, compute_fields


# ------------------------------------------------------------------
# expected_goals
# ------------------------------------------------------------------

def test_expected_goals_equal_elo():
    """Equal Elo → equal expected goals."""
    λ_a, λ_b = expected_goals(1800, 1800)
    assert math.isclose(λ_a, λ_b, rel_tol=1e-10)
    assert math.isclose(λ_a, DEFAULT_BASE_GOALS, rel_tol=1e-10)


def test_expected_goals_stronger_team_higher():
    """Higher Elo → higher λ."""
    λ_a, λ_b = expected_goals(2000, 1600)
    assert λ_a > λ_b


def test_expected_goals_symmetric():
    """Swapping teams swaps expected goals."""
    λ_a1, λ_b1 = expected_goals(2000, 1600)
    λ_a2, λ_b2 = expected_goals(1600, 2000)
    assert math.isclose(λ_a1, λ_b2, rel_tol=1e-10)
    assert math.isclose(λ_b1, λ_a2, rel_tol=1e-10)


def test_expected_goals_all_positive():
    """Expected goals must always be positive."""
    test_cases = [
        (2200, 1400),  # huge gap
        (1400, 2200),  # reversed
        (1800, 1800),  # equal
        (1500, 1500),  # low Elo
    ]
    for ea, eb in test_cases:
        λ_a, λ_b = expected_goals(ea, eb)
        assert λ_a > 0, f"elo=({ea},{eb}) gave λ_a={λ_a}"
        assert λ_b > 0, f"elo=({ea},{eb}) gave λ_b={λ_b}"


def test_expected_goals_custom_params():
    """Custom base_goals and elo_scale are respected."""
    λ_a, λ_b = expected_goals(2000, 1600, base_goals=1.5, elo_scale=400.0)
    # Lower elo_scale = more sensitive to Elo difference
    λ_a2, λ_b2 = expected_goals(2000, 1600, base_goals=1.5, elo_scale=1200.0)
    assert λ_a > λ_a2  # more sensitive → stronger team gets more goals
    assert λ_b < λ_b2  # more sensitive → weaker team gets fewer


# ------------------------------------------------------------------
# score_probability_matrix
# ------------------------------------------------------------------

def test_score_matrix_size():
    """Matrix should have (max_goals+1)^2 entries."""
    matrix = score_probability_matrix(1.2, 1.2, max_goals=5)
    assert len(matrix) == 36  # 6 × 6


def test_score_matrix_probabilities_sum_to_one():
    """Unnormalized matrix over full Poisson support sums to ≈1."""
    # With large enough max_goals, the truncated tail is negligible.
    matrix = score_probability_matrix(1.0, 1.0, max_goals=10)
    total = sum(matrix.values())
    assert math.isclose(total, 1.0, abs_tol=0.001)


def test_score_matrix_single_entry_in_range():
    """Every entry must be in [0, 1]."""
    matrix = score_probability_matrix(1.5, 0.8, max_goals=8)
    for (i, j), p in matrix.items():
        assert 0.0 <= p <= 1.0, f"P({i},{j}) = {p}"


def test_score_matrix_mode_near_lambda():
    """Most probable score should be near the expected goals."""
    matrix = score_probability_matrix(1.8, 0.7, max_goals=8)
    best = max(matrix, key=matrix.get)
    # A's most likely score should be 1 or 2 (λ=1.8)
    assert best[0] in (1, 2), f"Expected A's mode near 1.8, got {best[0]}"
    # B's most likely score should be 0 or 1 (λ=0.7)
    assert best[1] in (0, 1), f"Expected B's mode near 0.7, got {best[1]}"


# ------------------------------------------------------------------
# match_outcomes
# ------------------------------------------------------------------

def test_match_outcomes_sum_to_one():
    """P(A win) + P(draw) + P(B win) must sum to 1."""
    test_cases = [
        (1.2, 1.2),   # equal
        (1.8, 0.8),   # A stronger
        (0.6, 2.0),   # B stronger
        (1.5, 1.5),   # high scoring
        (0.5, 0.5),   # low scoring
    ]
    for λ_a, λ_b in test_cases:
        matrix = score_probability_matrix(λ_a, λ_b)
        p_a, p_d, p_b = match_outcomes(matrix)
        total = p_a + p_d + p_b
        assert math.isclose(total, 1.0, rel_tol=1e-10), \
            f"λ=({λ_a},{λ_b}): sum={total}"
        assert 0 <= p_a <= 1
        assert 0 <= p_d <= 1
        assert 0 <= p_b <= 1


def test_match_outcomes_equal_when_equal():
    """Equal λ → P(A) ≈ P(B)."""
    matrix = score_probability_matrix(1.2, 1.2)
    p_a, p_d, p_b = match_outcomes(matrix)
    assert math.isclose(p_a, p_b, abs_tol=0.02)


def test_match_outcomes_stronger_wins_more():
    """Higher λ → higher win probability."""
    matrix = score_probability_matrix(1.8, 0.8)
    p_a, p_d, p_b = match_outcomes(matrix)
    assert p_a > p_b


# ------------------------------------------------------------------
# top_scores
# ------------------------------------------------------------------

def test_top_scores_returns_three():
    scores = top_scores(score_probability_matrix(1.2, 1.2))
    assert len(scores) == 3


def test_top_scores_format():
    """Each score must be 'X-Y' format."""
    scores = top_scores(score_probability_matrix(1.2, 1.2))
    for s in scores:
        parts = s.split("-")
        assert len(parts) == 2
        assert parts[0].isdigit()
        assert parts[1].isdigit()


def test_top_scores_non_increasing_probability():
    """First score must be ≥ second ≥ third in probability."""
    matrix = score_probability_matrix(1.2, 1.2)
    scores = top_scores(matrix, 3)
    p1 = matrix[tuple(map(int, scores[0].split("-")))]
    p2 = matrix[tuple(map(int, scores[1].split("-")))]
    p3 = matrix[tuple(map(int, scores[2].split("-")))]
    assert p1 >= p2 >= p3


def test_top_scores_top_probability_is_best():
    """The top score must have the highest probability in the matrix."""
    matrix = score_probability_matrix(1.5, 0.9)
    scores = top_scores(matrix, 1)
    best_from_top = tuple(map(int, scores[0].split("-")))
    best_from_matrix = max(matrix, key=matrix.get)
    assert best_from_top == best_from_matrix


# ------------------------------------------------------------------
# EloPoisson class
# ------------------------------------------------------------------

def test_constructor_validates_params():
    with pytest.raises(ValueError, match="base_goals"):
        EloPoisson(base_goals=-1)
    with pytest.raises(ValueError, match="elo_scale"):
        EloPoisson(elo_scale=0)
    with pytest.raises(ValueError, match="max_goals"):
        EloPoisson(max_goals=2)


def test_predict_returns_all_records(sample_records):
    model = EloPoisson()
    result = model.predict(sample_records)
    assert len(result) == len(sample_records)


def test_predict_fills_probabilities(sample_records):
    model = EloPoisson()
    result = model.predict(sample_records)
    for r in result:
        assert r.p_a_win is not None
        assert r.p_draw is not None
        assert r.p_b_win is not None
        total = r.p_a_win + r.p_draw + r.p_b_win
        assert math.isclose(total, 1.0, rel_tol=1e-10), \
            f"{r.match_id}: sum={total}"


def test_predict_fills_top_scores(sample_records):
    model = EloPoisson()
    result = model.predict(sample_records)
    for r in result:
        assert r.top_score_1 is not None, f"{r.match_id}: top_score_1 is None"
        assert r.top_score_2 is not None
        assert r.top_score_3 is not None
        # Verify format
        for ts in [r.top_score_1, r.top_score_2, r.top_score_3]:
            parts = ts.split("-")
            assert len(parts) == 2


def test_predict_stronger_team_favored(sample_records):
    """Team with higher Elo should have higher win probability."""
    model = EloPoisson()
    result = model.predict(sample_records)
    for r in result:
        if r.elo_a > r.elo_b:
            assert r.p_a_win > r.p_b_win, \
                f"{r.match_id}: A (Elo {r.elo_a}) should beat B (Elo {r.elo_b})"
        elif r.elo_b > r.elo_a:
            assert r.p_b_win > r.p_a_win, \
                f"{r.match_id}: B (Elo {r.elo_b}) should beat A (Elo {r.elo_a})"


def test_predict_idempotent():
    """Running predict twice gives the same results."""
    model = EloPoisson()
    # Need fresh records each time because predict mutates
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV

    records1 = read_matches(SAMPLE_CSV)
    records2 = read_matches(SAMPLE_CSV)

    model.predict(records1)
    model.predict(records2)

    for r1, r2 in zip(records1, records2):
        assert math.isclose(r1.p_a_win, r2.p_a_win)
        assert math.isclose(r1.p_draw, r2.p_draw)
        assert r1.top_score_1 == r2.top_score_1


def test_predict_different_params_different_results(sample_records):
    """Changing parameters should change predictions."""
    model_default = EloPoisson()
    model_aggro = EloPoisson(base_goals=1.5, elo_scale=600.0)

    # Clone records by re-reading
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV

    records1 = read_matches(SAMPLE_CSV)
    records2 = read_matches(SAMPLE_CSV)

    model_default.predict(records1)
    model_aggro.predict(records2)

    # At least one record should have different probabilities
    any_diff = False
    for r1, r2 in zip(records1, records2):
        if not math.isclose(r1.p_a_win, r2.p_a_win, abs_tol=0.001):
            any_diff = True
            break
    assert any_diff, "Different params should produce different results"
