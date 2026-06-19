"""Tests verifying that post-match label fields never enter model inputs."""

import math
import pytest

from wcpm.data.schema import INPUT_FIELDS, LABEL_FIELDS, MatchRecord, compute_fields
from wcpm.models.baseline_odds import BaselineOdds


# ------------------------------------------------------------------
# Structural checks
# ------------------------------------------------------------------

def test_label_fields_not_in_input_fields():
    """LABEL_FIELDS must be completely disjoint from INPUT_FIELDS."""
    overlap = set(INPUT_FIELDS) & set(LABEL_FIELDS)
    assert not overlap, (
        f"These fields appear in both INPUT and LABEL sets: {overlap}\n"
        f"This would cause data leakage!"
    )


def test_input_fields_are_pre_match_only():
    """Every INPUT_FIELD must be something known before kickoff."""
    # actual_*, upset_label must NOT be in INPUT_FIELDS
    for field in INPUT_FIELDS:
        assert not field.startswith("actual_"), \
            f"'{field}' in INPUT_FIELDS looks like a post-match label"
    assert "upset_label" not in INPUT_FIELDS


def test_as_input_dict_excludes_labels(minimal_record):
    """as_input_dict() must return only INPUT_FIELDS, no label fields."""
    d = minimal_record.as_input_dict()
    for label_field in LABEL_FIELDS:
        assert label_field not in d, \
            f"LABEL field '{label_field}' leaked into as_input_dict()"


# ------------------------------------------------------------------
# Behavioral checks
# ------------------------------------------------------------------

def test_model_never_accesses_actual_fields(sample_records):
    """Even if actual_fields are set, BaselineOdds must ignore them."""
    model = BaselineOdds()

    # Set all actual fields to nonsense values that would break
    # probability calculations if accessed.
    for r in sample_records:
        r.actual_goals_a = -999
        r.actual_goals_b = -999
        r.actual_result = "garbage"
        r.upset_label = "nonsense"

    # Model should still produce valid predictions.
    result = model.predict(sample_records)
    for r in result:
        total = r.p_a_win + r.p_draw + r.p_b_win
        assert math.isclose(total, 1.0, rel_tol=1e-12), \
            f"{r.match_id}: probabilities don't sum to 1 (was actual data accessed?)"


def test_predict_same_with_or_without_labels(sample_records):
    """Predictions must be identical regardless of whether label fields
    are present or None."""
    model = BaselineOdds()

    # First pass: clear all labels
    for r in sample_records:
        r.actual_goals_a = None
        r.actual_goals_b = None
        r.actual_result = None
        r.upset_label = None
    result_no_labels = model.predict(sample_records)
    probs_no_labels = [(r.p_a_win, r.p_draw, r.p_b_win) for r in result_no_labels]

    # Second pass: set labels to values that would skew results if used
    for r in sample_records:
        r.actual_goals_a = 99
        r.actual_goals_b = 0
        r.actual_result = "a_win"
        r.upset_label = "expected"
    result_with_labels = model.predict(sample_records)
    probs_with_labels = [(r.p_a_win, r.p_draw, r.p_b_win) for r in result_with_labels]

    for i, ((pa_nl, pd_nl, pb_nl), (pa_wl, pd_wl, pb_wl)) in enumerate(
        zip(probs_no_labels, probs_with_labels)
    ):
        assert math.isclose(pa_nl, pa_wl, rel_tol=1e-12), \
            f"Record {i}: p_a_win differs when labels present"
        assert math.isclose(pd_nl, pd_wl, rel_tol=1e-12), \
            f"Record {i}: p_draw differs when labels present"
        assert math.isclose(pb_nl, pb_wl, rel_tol=1e-12), \
            f"Record {i}: p_b_win differs when labels present"
