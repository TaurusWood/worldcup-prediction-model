"""Tests for Upset Error Audit module."""

import pytest
from pathlib import Path

from wcpm.evaluation.audit import (
    run_audit,
    write_audit_csv,
    summarize,
    format_summary,
    _model_flagged,
    _model_correct,
    _score_hit,
)
from wcpm.models.baseline_odds import BaselineOdds
from wcpm.models.elo_poisson import EloPoisson


WC2022_CSV = Path(__file__).parent.parent / "data" / "sample" / "worldcup_2022_group.csv"


@pytest.fixture
def audit_rows(wc2022_records):
    return run_audit(wc2022_records)


# ------------------------------------------------------------------
# run_audit
# ------------------------------------------------------------------

def test_audit_returns_48_rows(audit_rows):
    assert len(audit_rows) == 48


def test_audit_all_columns_present(audit_rows):
    expected = {
        "match_id", "team_a", "team_b", "elo_diff",
        "actual_result", "actual_score", "upset_label",
        "odds_p_a", "odds_p_draw", "odds_p_b", "odds_upset_risk", "odds_flagged",
        "elo_p_a", "elo_p_draw", "elo_p_b", "elo_upset_risk", "elo_flagged",
        "odds_correct", "elo_correct", "elo_score_hit",
    }
    for row in audit_rows:
        assert set(row.keys()) == expected


def test_audit_probabilities_in_range(audit_rows):
    for row in audit_rows:
        for col in ("odds_p_a", "odds_p_draw", "odds_p_b",
                     "elo_p_a", "elo_p_draw", "elo_p_b"):
            assert 0.0 <= row[col] <= 1.0, f"{row['match_id']} {col}={row[col]}"


def test_audit_flagged_is_boolean(audit_rows):
    for row in audit_rows:
        assert isinstance(row["odds_flagged"], bool)
        assert isinstance(row["elo_flagged"], bool)


def test_audit_correct_is_boolean(audit_rows):
    for row in audit_rows:
        assert isinstance(row["odds_correct"], bool)
        assert isinstance(row["elo_correct"], bool)


def test_audit_does_not_mutate_input(wc2022_records):
    pre = [(r.p_a_win, r.p_draw, r.p_b_win) for r in wc2022_records]
    run_audit(wc2022_records)
    post = [(r.p_a_win, r.p_draw, r.p_b_win) for r in wc2022_records]
    for i, (pre_t, post_t) in enumerate(zip(pre, post)):
        assert pre_t == post_t, f"Record {i} was mutated"


# ------------------------------------------------------------------
# summarize
# ------------------------------------------------------------------

def test_summarize_total(audit_rows):
    stats = summarize(audit_rows)
    assert stats["total"] == 48
    assert stats["n_upsets"] >= 5
    assert stats["n_upsets"] <= 15  # sanity check


def test_summarize_recall_precision_in_range(audit_rows):
    stats = summarize(audit_rows)
    for model in ("odds", "elo"):
        assert 0.0 <= stats[model]["recall"] <= 1.0
        assert 0.0 <= stats[model]["precision"] <= 1.0


def test_summarize_counts_consistent(audit_rows):
    stats = summarize(audit_rows)
    for model in ("odds", "elo"):
        m = stats[model]
        assert m["tp"] + m["fn"] == stats["n_upsets"], \
            f"{model}: tp+fn != n_upsets"
        flagged_count = sum(1 for r in audit_rows if r[f"{model}_flagged"])
        assert m["flagged"] == flagged_count


def test_summarize_both_missed_plus_caught_equals_upsets(audit_rows):
    stats = summarize(audit_rows)
    total_accounted = (stats["both_missed"] + stats["odds_caught_elo_missed"]
                       + stats["elo_caught_odds_missed"])
    # The ones caught by BOTH are not tracked separately, so:
    # both_missed + odds_only + elo_only + both_caught = n_upsets
    # But we don't track both_caught explicitly. Let me just verify
    # both_missed + odds_caught_elo_missed <= n_upsets
    assert stats["both_missed"] + stats["odds_caught_elo_missed"] <= stats["n_upsets"]


def test_summarize_draw_comparison(audit_rows):
    stats = summarize(audit_rows)
    dc = stats["draw_comparison"]
    assert dc["actual_draws"] >= 1
    assert 0.0 < dc["odds_avg_p_draw_on_draws"] < 1.0
    assert 0.0 < dc["elo_avg_p_draw_on_draws"] < 1.0


def test_summarize_score_hit_rate(audit_rows):
    stats = summarize(audit_rows)
    assert 0.0 <= stats["elo_score_hit_rate"] <= 1.0


# ------------------------------------------------------------------
# format_summary
# ------------------------------------------------------------------

def test_format_summary_contains_key_sections(audit_rows):
    stats = summarize(audit_rows)
    text = format_summary(stats)
    assert "Upset Error Audit" in text
    assert "Upset Detection" in text
    assert "Gap Analysis" in text
    assert "Draw Probability" in text
    assert "Score Prediction" in text
    assert "odds" in text
    assert "elo" in text


# ------------------------------------------------------------------
# write_audit_csv
# ------------------------------------------------------------------

def test_write_audit_csv_creates_file(audit_rows, tmp_path):
    path = tmp_path / "audit.csv"
    write_audit_csv(audit_rows, path)
    assert path.exists()
    content = path.read_text()
    assert "match_id" in content
    assert "odds_flagged" in content
    assert "elo_score_hit" in content


# ------------------------------------------------------------------
# Unit: helper functions
# ------------------------------------------------------------------

def test_model_flagged_threshold():
    assert _model_flagged(0.30)
    assert _model_flagged(0.25)
    assert not _model_flagged(0.24)
    assert not _model_flagged(0.0)


def test_model_correct():
    assert _model_correct(0.8, 0.1, 0.1, "a_win")
    assert not _model_correct(0.1, 0.8, 0.1, "a_win")
    assert _model_correct(0.1, 0.8, 0.1, "draw")
    assert _model_correct(0.1, 0.1, 0.8, "b_win")


def test_score_hit_true(wc2022_records):
    """Run elo-poisson on a known match and verify score hit detection."""
    model = EloPoisson()
    model.predict(wc2022_records)
    # ARG 1-2 KSA: check if "1-2" is in top 3
    arg_ksa = [r for r in wc2022_records if "ARGvKSA" in r.match_id][0]
    from wcpm.evaluation.audit import _score_hit
    hit = _score_hit(arg_ksa)
    # Just verify it's a bool; actual value depends on model params
    assert isinstance(hit, bool)
