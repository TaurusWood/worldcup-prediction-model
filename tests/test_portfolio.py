"""Tests for score portfolio generation."""

from pathlib import Path

from wcpm.data.io import read_matches
from wcpm.models.market_elo_score import MarketEloScoreModel
from wcpm.portfolio import build_match_portfolio, build_portfolios, format_portfolio, optimize_combinations


LIVE_TXT = Path(__file__).parent.parent / "data" / "live" / "2026-06-20.txt"


def _live_records():
    from wcpm.data.text_input import parse_text

    records = parse_text(LIVE_TXT.read_text(encoding="utf-8"))
    MarketEloScoreModel().predict(records)
    return records


def test_portfolio_usa_has_upset_protection():
    records = _live_records()
    portfolio = build_match_portfolio(records[0])
    main_scores = [pick.score for pick in portfolio.main]
    cover_scores = [pick.score for pick in portfolio.cover]
    upset_scores = [pick.score for pick in portfolio.upset]

    assert main_scores == ["1-0", "2-0"]
    assert "1-1" in cover_scores
    assert upset_scores, "USA-Australia high upset risk should include an underdog score"


def test_portfolio_balanced_match_has_no_upset_bucket():
    records = _live_records()
    portfolio = build_match_portfolio(records[1])
    assert portfolio.main
    assert portfolio.cover
    assert portfolio.upset == ()


def test_format_portfolio_contains_plans():
    text = format_portfolio(_live_records())
    assert "Per-Match Picks" in text
    assert "Optimized Portfolio" in text
    assert "Conservative" in text
    assert "Balanced" in text
    assert "Upset-Protected" in text
    assert "USA vs Australia" in text


def test_optimizer_respects_max_combinations():
    portfolios = build_portfolios(_live_records())
    combos = optimize_combinations(portfolios, max_combinations=3)
    assert len(combos) == 3


def test_optimizer_sorts_by_combination_probability():
    portfolios = build_portfolios(_live_records())
    combos = optimize_combinations(portfolios, max_combinations=8)
    probabilities = [combo.probability for combo in combos]
    assert probabilities == sorted(probabilities, reverse=True)


def test_optimizer_keeps_high_risk_protection_path():
    portfolios = build_portfolios(_live_records())
    combos = optimize_combinations(portfolios, max_combinations=4)
    assert any(
        any(pick.match_id.startswith("LIVE_001") and pick.bucket in ("cover", "upset") for pick in combo.picks)
        for combo in combos
    )


def test_format_portfolio_accepts_optimized_limit():
    text = format_portfolio(_live_records(), max_optimized=3)
    assert "Top 3 combinations" in text


def test_live_results_can_be_read():
    records = read_matches(Path(__file__).parent.parent / "data" / "live" / "worldcup_2026_results.csv")
    assert len(records) >= 2
    assert all(r.actual_result for r in records)
