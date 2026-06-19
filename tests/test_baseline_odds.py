"""Tests for Baseline 0: odds-implied probability model."""

import math
import pytest

from wcpm.models.baseline_odds import overround_correct, BaselineOdds


# ------------------------------------------------------------------
# overround_correct — mathematical correctness
# ------------------------------------------------------------------

def test_overround_sum_to_one_various_odds():
    """overround_correct must always return probabilities that sum to 1."""
    test_cases = [
        (2.0, 3.2, 3.5),
        (1.5, 4.0, 6.0),
        (3.0, 3.0, 3.0),
        (1.1, 8.0, 20.0),
        (1.01, 34.0, 101.0),
        (1.8, 3.4, 4.2),
        (4.5, 1.6, 4.0),
    ]
    for oa, od, ob in test_cases:
        pa, pd, pb = overround_correct(oa, od, ob)
        total = pa + pd + pb
        assert math.isclose(total, 1.0, rel_tol=1e-12), \
            f"odds=({oa},{od},{ob}) gave sum={total}"


def test_overround_correct_known_values(known_odds_probs):
    """Pre-computed correct values for odds=[2.0, 3.2, 3.5]."""
    oa, od, ob, exp_a, exp_d, exp_b = known_odds_probs
    pa, pd, pb = overround_correct(oa, od, ob)
    assert math.isclose(pa, exp_a, rel_tol=1e-10)
    assert math.isclose(pd, exp_d, rel_tol=1e-10)
    assert math.isclose(pb, exp_b, rel_tol=1e-10)


def test_overround_all_equal():
    """Equal odds (3.0, 3.0, 3.0) must produce equal probabilities."""
    pa, pd, pb = overround_correct(3.0, 3.0, 3.0)
    assert math.isclose(pa, 1 / 3, rel_tol=1e-10)
    assert math.isclose(pd, 1 / 3, rel_tol=1e-10)
    assert math.isclose(pb, 1 / 3, rel_tol=1e-10)


def test_overround_order_preserved():
    """Lower odds (higher raw probability) → higher corrected probability."""
    pa, pd, pb = overround_correct(1.5, 4.0, 6.0)
    assert pa > pd
    assert pa > pb
    assert pd > pb  # 4.0 < 6.0 → draw more likely than B win


def test_overround_symmetric():
    """Swapping A/B odds swaps A/B probabilities, draw unchanged."""
    pa1, pd1, pb1 = overround_correct(1.5, 4.0, 6.0)
    pa2, pd2, pb2 = overround_correct(6.0, 4.0, 1.5)
    assert math.isclose(pa1, pb2, rel_tol=1e-10)
    assert math.isclose(pb1, pa2, rel_tol=1e-10)
    assert math.isclose(pd1, pd2, rel_tol=1e-10)


# ------------------------------------------------------------------
# overround_correct — edge cases
# ------------------------------------------------------------------

def test_negative_odds_raises():
    with pytest.raises(ValueError, match="odds_a_win"):
        overround_correct(0.0, 3.0, 4.0)
    with pytest.raises(ValueError, match="odds_draw"):
        overround_correct(2.0, -1.0, 4.0)
    with pytest.raises(ValueError, match="odds_b_win"):
        overround_correct(2.0, 3.0, 0.0)


def test_nan_odds_raises():
    with pytest.raises(ValueError, match="NaN"):
        overround_correct(float("nan"), 3.0, 4.0)


def test_inf_odds_raises():
    with pytest.raises(ValueError, match="infinite"):
        overround_correct(float("inf"), 3.0, 4.0)


def test_negative_overround_still_works():
    """If odds imply negative overround (arbitrage), formula still produces
    valid probabilities that sum to 1."""
    # odds that imply total raw < 1 → negative overround
    pa, pd, pb = overround_correct(1.02, 1.02, 1.02)
    total = pa + pd + pb
    assert math.isclose(total, 1.0, rel_tol=1e-12)
    assert all(0 <= p <= 1 for p in (pa, pd, pb))


# ------------------------------------------------------------------
# BaselineOdds class
# ------------------------------------------------------------------

def test_predict_returns_all_records(sample_records):
    model = BaselineOdds()
    result = model.predict(sample_records)
    assert len(result) == len(sample_records)


def test_predict_fills_probabilities(sample_records):
    model = BaselineOdds()
    result = model.predict(sample_records)
    for r in result:
        assert r.p_a_win is not None
        assert r.p_draw is not None
        assert r.p_b_win is not None
        total = r.p_a_win + r.p_draw + r.p_b_win
        assert math.isclose(total, 1.0, rel_tol=1e-12), \
            f"{r.match_id}: sum={total}"
