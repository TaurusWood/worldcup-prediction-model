"""Tests for wcpm.data.schema — MatchRecord, validation, field sets."""

import math
import pytest

from wcpm.data.schema import (
    INPUT_FIELDS,
    LABEL_FIELDS,
    MatchRecord,
    compute_fields,
    validate_input,
    validate_dataset,
)


# ------------------------------------------------------------------
# Field set invariants
# ------------------------------------------------------------------

def test_input_label_fields_disjoint():
    """INPUT_FIELDS and LABEL_FIELDS must share no common keys."""
    assert set(INPUT_FIELDS).isdisjoint(LABEL_FIELDS), \
        f"Overlap: {set(INPUT_FIELDS) & set(LABEL_FIELDS)}"


def test_input_fields_is_tuple():
    assert isinstance(INPUT_FIELDS, tuple)


def test_label_fields_is_tuple():
    assert isinstance(LABEL_FIELDS, tuple)


# ------------------------------------------------------------------
# compute_fields
# ------------------------------------------------------------------

def test_elo_diff_computation(minimal_record):
    assert minimal_record.elo_diff == minimal_record.elo_a - minimal_record.elo_b


def test_compute_fields_fills_market_implied(minimal_record):
    """compute_fields fills market_implied_* (input features), NOT p_* (model output)."""
    assert minimal_record.market_implied_a is not None
    assert minimal_record.market_implied_draw is not None
    assert minimal_record.market_implied_b is not None
    # Model output must NOT be set by compute_fields
    assert minimal_record.p_a_win is None
    assert minimal_record.p_draw is None
    assert minimal_record.p_b_win is None


def test_compute_fields_probability_sum(minimal_record):
    total = (minimal_record.market_implied_a
             + minimal_record.market_implied_draw
             + minimal_record.market_implied_b)
    assert math.isclose(total, 1.0, rel_tol=1e-12)


# ------------------------------------------------------------------
# validate_input
# ------------------------------------------------------------------

def test_validate_valid_record(minimal_record):
    assert validate_input(minimal_record) == []


def test_validate_empty_match_id():
    r = MatchRecord("", "A", "B", 2.0, 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("match_id" in e for e in errors)


def test_validate_same_teams():
    r = MatchRecord("T1", "A", "A", 2.0, 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("different" in e for e in errors)


def test_validate_non_positive_odds():
    r = MatchRecord("T1", "A", "B", 0.0, 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("positive" in e for e in errors)


def test_validate_negative_odds():
    r = MatchRecord("T1", "A", "B", -1.0, 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("positive" in e for e in errors)


def test_validate_nan_odds():
    r = MatchRecord("T1", "A", "B", float("nan"), 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("finite" in e for e in errors)


def test_validate_inf_odds():
    r = MatchRecord("T1", "A", "B", float("inf"), 3.0, 4.0, 1800.0, 1700.0)
    errors = validate_input(r)
    assert any("finite" in e for e in errors)


def test_validate_non_positive_elo():
    r = MatchRecord("T1", "A", "B", 2.0, 3.0, 4.0, 0.0, 1700.0)
    errors = validate_input(r)
    assert any("elo_a" in e for e in errors)


def test_validate_elo_diff_mismatch(minimal_record):
    minimal_record.elo_diff = 9999.0  # wrong!
    errors = validate_input(minimal_record)
    assert any("elo_diff" in e for e in errors)


def test_validate_market_implied_sum_wrong(minimal_record):
    minimal_record.market_implied_b = 0.5  # breaks the sum
    errors = validate_input(minimal_record)
    assert any("market implied probabilities sum" in e for e in errors)


# ------------------------------------------------------------------
# validate_dataset
# ------------------------------------------------------------------

def test_validate_dataset_no_duplicates(sample_records):
    assert validate_dataset(sample_records) == []


def test_validate_dataset_duplicate_id():
    r1 = MatchRecord("DUP", "A", "B", 2.0, 3.0, 4.0, 1800.0, 1700.0)
    r2 = MatchRecord("DUP", "C", "D", 2.0, 3.0, 4.0, 1600.0, 1500.0)
    errors = validate_dataset([r1, r2])
    assert any("Duplicate" in e for e in errors)
