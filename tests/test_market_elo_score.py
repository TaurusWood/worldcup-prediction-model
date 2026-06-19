"""Tests for MarketEloScoreModel — Production v0."""

import math
import pytest

from wcpm.models.market_elo_score import MarketEloScoreModel
from wcpm.models.baseline_odds import BaselineOdds
from wcpm.models.elo_poisson import EloPoisson


def test_predict_probabilities_match_odds(sample_records):
    """1X2 probs must equal market_implied (pure odds)."""
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV

    mes = MarketEloScoreModel()
    odds = BaselineOdds()

    mes_records = read_matches(SAMPLE_CSV)
    odds_records = read_matches(SAMPLE_CSV)

    mes.predict(mes_records)
    odds.predict(odds_records)

    for m, o in zip(mes_records, odds_records):
        assert math.isclose(m.p_a_win, o.p_a_win, rel_tol=1e-10), \
            f"market-elo p_a={m.p_a_win}, odds p_a={o.p_a_win}"
        assert math.isclose(m.p_draw, o.p_draw, rel_tol=1e-10)
        assert math.isclose(m.p_b_win, o.p_b_win, rel_tol=1e-10)


def test_predict_scores_match_elo(sample_records):
    """top_score_* must match EloPoisson output."""
    from wcpm.data.io import read_matches
    from tests.conftest import SAMPLE_CSV

    mes = MarketEloScoreModel()
    elo = EloPoisson()

    mes_records = read_matches(SAMPLE_CSV)
    elo_records = read_matches(SAMPLE_CSV)

    mes.predict(mes_records)
    elo.predict(elo_records)

    for m, e in zip(mes_records, elo_records):
        assert m.top_score_1 == e.top_score_1
        assert m.top_score_2 == e.top_score_2
        assert m.top_score_3 == e.top_score_3


def test_predict_probabilities_sum_to_one(sample_records):
    model = MarketEloScoreModel()
    model.predict(sample_records)
    for r in sample_records:
        total = r.p_a_win + r.p_draw + r.p_b_win
        assert math.isclose(total, 1.0, rel_tol=1e-10)


def test_predict_scores_are_non_empty(sample_records):
    model = MarketEloScoreModel()
    model.predict(sample_records)
    for r in sample_records:
        assert r.top_score_1 is not None
        assert r.top_score_2 is not None
        assert r.top_score_3 is not None
        assert "-" in r.top_score_1


def test_predict_returns_all_records(sample_records):
    model = MarketEloScoreModel()
    result = model.predict(sample_records)
    assert len(result) == len(sample_records)


def test_predict_upset_risk_behavior(sample_records):
    """Verify upset_risk can be computed from market-elo output (via compute_upset_risk)."""
    from wcpm.data.io import compute_upset_risk

    model = MarketEloScoreModel()
    model.predict(sample_records)
    for r in sample_records:
        risk = compute_upset_risk(r.p_a_win, r.p_draw, r.p_b_win)
        assert 0.0 <= risk <= 1.0
