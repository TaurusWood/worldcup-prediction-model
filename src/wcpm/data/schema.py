"""Match data schema and validation for WCPM-v1.

Defines the canonical field sets, MatchRecord dataclass, and validation logic.
Every module that touches match data must reference these definitions.
"""

import math
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Canonical field sets
# ---------------------------------------------------------------------------
# These are the AUTHORITATIVE definitions of what fields are available
# pre-match (input) vs post-match (label).  Every other module must derive
# its field lists from these constants, never hard-code its own copy.

INPUT_FIELDS = (
    "match_id",
    "team_a",
    "team_b",
    "odds_a_win",
    "odds_draw",
    "odds_b_win",
    "elo_a",
    "elo_b",
)

LABEL_FIELDS = (
    "actual_goals_a",
    "actual_goals_b",
    "actual_result",
    "upset_label",
)

# Sanity check at import time: the two sets must not overlap.
assert set(INPUT_FIELDS).isdisjoint(LABEL_FIELDS), \
    "INPUT_FIELDS and LABEL_FIELDS must be disjoint"


# ---------------------------------------------------------------------------
# MatchRecord
# ---------------------------------------------------------------------------

@dataclass
class MatchRecord:
    """One World Cup group-stage match.

    Input fields (pre-match, always required) are positional-only in spirit;
    label fields are keyword-only and default to None.

    Computed fields (elo_diff, market_implied_*) are populated by
    ``compute_fields()``, not by the caller.

    Model output fields (p_a_win, p_draw, p_b_win) are set exclusively by
    model ``predict()`` methods — never by data-loading code.
    """

    # -- input fields (pre-match available) --------------------------------
    match_id: str
    team_a: str
    team_b: str
    odds_a_win: float
    odds_draw: float
    odds_b_win: float
    elo_a: float
    elo_b: float

    # -- computed fields (derived from inputs) -----------------------------
    elo_diff: Optional[float] = None
    market_implied_a: Optional[float] = None   # overround-corrected from odds
    market_implied_draw: Optional[float] = None
    market_implied_b: Optional[float] = None

    # -- label fields (post-match only) ------------------------------------
    actual_goals_a: Optional[int] = None
    actual_goals_b: Optional[int] = None
    actual_result: Optional[str] = None   # "a_win" | "draw" | "b_win"
    upset_label: Optional[str] = None

    # -- prediction output fields (set by model.predict()) -----------------
    p_a_win: Optional[float] = None
    p_draw: Optional[float] = None
    p_b_win: Optional[float] = None
    top_score_1: Optional[str] = None   # e.g. "1-0"
    top_score_2: Optional[str] = None
    top_score_3: Optional[str] = None

    def as_input_dict(self) -> dict:
        """Return only the pre-match input fields as a dict."""
        return {k: getattr(self, k) for k in INPUT_FIELDS}

    def as_label_dict(self) -> dict:
        """Return only the post-match label fields as a dict (excludes None)."""
        return {k: getattr(self, k) for k in LABEL_FIELDS if getattr(self, k) is not None}


# ---------------------------------------------------------------------------
# Field computation
# ---------------------------------------------------------------------------

def compute_fields(record: MatchRecord) -> MatchRecord:
    """Fill in derived input-feature fields (elo_diff, market_implied_*).

    These are INPUT-SIDE features computed from raw odds, NOT model outputs.
    Model predictions (p_a_win, p_draw, p_b_win) are set by model.predict().

    Returns *record* so it can be used in a pipeline.
    """
    record.elo_diff = record.elo_a - record.elo_b

    # Overround-corrected implied probabilities — these are input features,
    # not model predictions.  They represent what the betting market thinks,
    # before any model adjustment.
    raw_a = 1.0 / record.odds_a_win
    raw_d = 1.0 / record.odds_draw
    raw_b = 1.0 / record.odds_b_win
    overround = raw_a + raw_d + raw_b - 1.0
    record.market_implied_a = raw_a / (1.0 + overround)
    record.market_implied_draw = raw_d / (1.0 + overround)
    record.market_implied_b = raw_b / (1.0 + overround)

    return record


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_input(record: MatchRecord) -> list[str]:
    """Validate a pre-match record.

    Returns a list of error messages (empty = valid).  This intentionally
    does NOT raise exceptions so callers can collect all errors at once.
    """
    errors: list[str] = []

    # -- match_id ----------------------------------------------------------
    if not record.match_id or not record.match_id.strip():
        errors.append(f"[{record.match_id}] match_id must be non-empty")

    # -- team names --------------------------------------------------------
    if not record.team_a or not record.team_a.strip():
        errors.append(f"[{record.match_id}] team_a must be non-empty")
    if not record.team_b or not record.team_b.strip():
        errors.append(f"[{record.match_id}] team_b must be non-empty")
    if record.team_a == record.team_b:
        errors.append(f"[{record.match_id}] team_a and team_b must be different")

    # -- odds (must be positive) -------------------------------------------
    for field_name in ("odds_a_win", "odds_draw", "odds_b_win"):
        val = getattr(record, field_name)
        if val is None or val <= 0:
            errors.append(f"[{record.match_id}] {field_name} must be positive, got {val}")
        elif math.isnan(val) or math.isinf(val):
            errors.append(f"[{record.match_id}] {field_name} must be finite, got {val}")

    # -- Elo (must be positive) --------------------------------------------
    for field_name in ("elo_a", "elo_b"):
        val = getattr(record, field_name)
        if val is None or val <= 0:
            errors.append(f"[{record.match_id}] {field_name} must be positive, got {val}")

    # -- elo_diff consistency ----------------------------------------------
    if record.elo_diff is not None:
        expected = record.elo_a - record.elo_b
        if not math.isclose(record.elo_diff, expected, rel_tol=1e-9):
            errors.append(
                f"[{record.match_id}] elo_diff={record.elo_diff} but "
                f"elo_a - elo_b = {expected}"
            )

    # -- market implied probability sum -----------------------------------
    if (record.market_implied_a is not None
            and record.market_implied_draw is not None
            and record.market_implied_b is not None):
        total = record.market_implied_a + record.market_implied_draw + record.market_implied_b
        if not math.isclose(total, 1.0, rel_tol=1e-6):
            errors.append(
                f"[{record.match_id}] market implied probabilities sum to {total}, "
                f"expected 1.0"
            )

    return errors


def validate_dataset(records: list[MatchRecord]) -> list[str]:
    """Validate a full dataset (batch of MatchRecord)."""
    errors: list[str] = []
    seen_ids: set[str] = set()
    for r in records:
        if r.match_id in seen_ids:
            errors.append(f"Duplicate match_id: {r.match_id}")
        seen_ids.add(r.match_id)
        errors.extend(validate_input(r))
    return errors
