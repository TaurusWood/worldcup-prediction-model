"""Tests for evaluation pipeline: evaluate_model, compare_models."""

import math
import pytest
from pathlib import Path

from wcpm.evaluation.evaluate import evaluate_model, compare_models, format_comparison
from wcpm.models.baseline_odds import BaselineOdds
from wcpm.models.elo_poisson import EloPoisson


LABELED_CSV = Path(__file__).parent.parent / "data" / "sample" / "sample_labeled.csv"


@pytest.fixture
def labeled_records():
    """10 matches with actual results from 2022 World Cup."""
    from wcpm.data.io import read_matches
    return read_matches(LABELED_CSV)


# ------------------------------------------------------------------
# evaluate_model
# ------------------------------------------------------------------

def test_evaluate_model_has_required_keys(labeled_records):
    model = BaselineOdds()
    model.predict(labeled_records)
    result = evaluate_model(labeled_records, model_name="odds")
    assert result["model"] == "odds"
    assert result["n"] == 10
    assert "brier" in result
    assert "accuracy" in result
    assert "upset_recall" in result
    assert "upset_precision" in result


def test_evaluate_model_brier_in_range(labeled_records):
    """Brier score must be in [0, 2]."""
    for model_cls, name in [(BaselineOdds, "odds"), (EloPoisson, "elo-poisson")]:
        model = model_cls()
        model.predict(labeled_records)
        result = evaluate_model(labeled_records, model_name=name)
        assert 0.0 <= result["brier"] <= 2.0, f"{name}: brier={result['brier']}"


def test_evaluate_model_accuracy_in_range(labeled_records):
    """Accuracy must be in [0, 1]."""
    for model_cls, name in [(BaselineOdds, "odds"), (EloPoisson, "elo-poisson")]:
        model = model_cls()
        model.predict(labeled_records)
        result = evaluate_model(labeled_records, model_name=name)
        assert 0.0 <= result["accuracy"] <= 1.0


def test_evaluate_model_recall_precision_in_range(labeled_records):
    """Recall/precision must be in [0, 1]."""
    for model_cls, name in [(BaselineOdds, "odds"), (EloPoisson, "elo-poisson")]:
        model = model_cls()
        model.predict(labeled_records)
        result = evaluate_model(labeled_records, model_name=name)
        assert 0.0 <= result["upset_recall"] <= 1.0
        assert 0.0 <= result["upset_precision"] <= 1.0


def test_evaluate_model_no_labels_graceful():
    """Records without actual_result should not crash."""
    from wcpm.data.schema import MatchRecord
    r = MatchRecord("T1", "A", "B", 2.0, 3.0, 4.0, 1800.0, 1700.0)
    from wcpm.data.schema import compute_fields
    compute_fields(r)
    model = BaselineOdds()
    model.predict([r])
    result = evaluate_model([r], model_name="test")
    assert "error" in result


# ------------------------------------------------------------------
# compare_models
# ------------------------------------------------------------------

def test_compare_models_returns_both(labeled_records):
    result = compare_models(labeled_records)
    assert "odds" in result
    assert "elo-poisson" in result
    assert result["odds"]["n"] == result["elo-poisson"]["n"]


def test_compare_models_does_not_mutate_input(labeled_records):
    """compare_models must not change the input records."""
    # Capture pre-comparison state
    pre_a = [r.p_a_win for r in labeled_records]
    compare_models(labeled_records)
    # After comparison, p_* should be restored (via deepcopy)
    post_a = [r.p_a_win for r in labeled_records]
    for i, (pre, post) in enumerate(zip(pre_a, post_a)):
        if pre is None and post is None:
            continue
        if pre is not None and post is not None:
            assert math.isclose(pre, post, rel_tol=1e-10), \
                f"Record {i}: p_a_win changed from {pre} to {post}"


# ------------------------------------------------------------------
# format_comparison
# ------------------------------------------------------------------

def test_format_comparison_returns_string(labeled_records):
    comparison = compare_models(labeled_records)
    text = format_comparison(comparison)
    assert isinstance(text, str)
    assert "odds" in text
    assert "elo-poisson" in text
    assert "brier" in text
    assert "accuracy" in text
    assert "upset_recall" in text
    assert "upset_precision" in text


def test_format_comparison_mentions_threshold(labeled_records):
    comparison = compare_models(labeled_records, upset_threshold=0.3)
    text = format_comparison(comparison)
    assert "0.3" in text
