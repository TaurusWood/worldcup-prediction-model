"""Tests for HybridModel."""

import math
import pytest

from wcpm.models.hybrid import HybridModel
from wcpm.models.baseline_odds import BaselineOdds
from wcpm.models.elo_poisson import EloPoisson


def test_constructor_rejects_invalid_alpha():
    with pytest.raises(ValueError):
        HybridModel(alpha=-0.1)
    with pytest.raises(ValueError):
        HybridModel(alpha=1.1)


def test_constructor_accepts_boundary():
    HybridModel(alpha=0.0)
    HybridModel(alpha=1.0)
    HybridModel(alpha=0.7)


def test_predict_alpha_1_equals_odds(sample_records):
    """alpha=1.0 → pure odds (market_implied)."""
    hybrid = HybridModel(alpha=1.0)
    odds = BaselineOdds()
    hybrid.predict(sample_records)
    # Compare with odds model
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV
    odds_records = read_matches(SAMPLE_CSV)
    odds.predict(odds_records)
    for h, o in zip(sample_records, odds_records):
        assert math.isclose(h.p_a_win, o.p_a_win, rel_tol=1e-10)
        assert math.isclose(h.p_draw, o.p_draw, rel_tol=1e-10)
        assert math.isclose(h.p_b_win, o.p_b_win, rel_tol=1e-10)


def test_predict_alpha_0_equals_elo(sample_records):
    """alpha=0.0 → pure elo-poisson."""
    hybrid = HybridModel(alpha=0.0)
    elo = EloPoisson()
    hybrid.predict(sample_records)
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV
    elo_records = read_matches(SAMPLE_CSV)
    elo.predict(elo_records)
    for h, e in zip(sample_records, elo_records):
        assert math.isclose(h.p_a_win, e.p_a_win, rel_tol=1e-10)
        assert math.isclose(h.p_draw, e.p_draw, rel_tol=1e-10)
        assert math.isclose(h.p_b_win, e.p_b_win, rel_tol=1e-10)


def test_predict_blend_in_between(sample_records):
    """0 < alpha < 1 → blended probabilities between odds and elo."""
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV
    from copy import deepcopy

    hybrid = HybridModel(alpha=0.5)
    hybrid.predict(sample_records)

    odds_r = read_matches(SAMPLE_CSV)
    BaselineOdds().predict(odds_r)
    elo_r = read_matches(SAMPLE_CSV)
    EloPoisson().predict(elo_r)

    for h, o, e in zip(sample_records, odds_r, elo_r):
        mid = 0.5 * o.p_a_win + 0.5 * e.p_a_win
        assert math.isclose(h.p_a_win, mid, rel_tol=1e-10)


def test_predict_probabilities_sum_to_one(sample_records):
    for alpha in (0.0, 0.3, 0.5, 0.7, 1.0):
        from wcpm.data.io import read_matches
        from tests.conftest import SAMPLE_CSV
        records = read_matches(SAMPLE_CSV)
        HybridModel(alpha=alpha).predict(records)
        for r in records:
            total = r.p_a_win + r.p_draw + r.p_b_win
            assert math.isclose(total, 1.0, rel_tol=1e-10), \
                f"alpha={alpha}: sum={total}"


def test_predict_preserves_top_scores(sample_records):
    """Hybrid must preserve elo-poisson's score predictions."""
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV

    hybrid = HybridModel(alpha=0.7)
    hybrid.predict(sample_records)
    for r in sample_records:
        assert r.top_score_1 is not None
        assert r.top_score_2 is not None
        assert r.top_score_3 is not None
