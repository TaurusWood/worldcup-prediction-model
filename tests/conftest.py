"""Shared fixtures for all WCPM tests."""

import math
import pytest
from pathlib import Path

from wcpm.data.schema import MatchRecord, compute_fields, INPUT_FIELDS, LABEL_FIELDS


SAMPLE_CSV = Path(__file__).parent.parent / "data" / "sample" / "sample_matches.csv"
LABELED_CSV = Path(__file__).parent.parent / "data" / "sample" / "sample_labeled.csv"
WC2022_CSV = Path(__file__).parent.parent / "data" / "sample" / "worldcup_2022_group.csv"


@pytest.fixture
def sample_csv_path() -> Path:
    """Path to the sample match CSV."""
    return SAMPLE_CSV


@pytest.fixture
def sample_records() -> list[MatchRecord]:
    """Five pre-validated MatchRecord objects from sample CSV."""
    from wcpm.data.io import read_matches
    return read_matches(SAMPLE_CSV)


@pytest.fixture
def wc2022_records() -> list[MatchRecord]:
    """All 48 2022 World Cup group-stage matches with labels."""
    from wcpm.data.io import read_matches
    return read_matches(WC2022_CSV)


@pytest.fixture
def minimal_record() -> MatchRecord:
    """A single valid MatchRecord."""
    r = MatchRecord(
        match_id="TEST001",
        team_a="TeamA",
        team_b="TeamB",
        odds_a_win=2.0,
        odds_draw=3.2,
        odds_b_win=3.5,
        elo_a=1800.0,
        elo_b=1750.0,
    )
    return compute_fields(r)


# ---------------------------------------------------------------------------
# Pre-computed overround values for known odds
# ---------------------------------------------------------------------------

@pytest.fixture
def known_odds_probs() -> tuple:
    """Return (odds_a, odds_d, odds_b, expected_p_a, expected_p_d, expected_p_b).

    odds = [2.0, 3.2, 3.5]
    raw  = [0.5, 0.3125, 0.285714...]  sum = 1.098214...
    overround = 0.098214...
    corrected:
      p_a = 0.5 / 1.098214 = 0.455284...
      p_d = 0.3125 / 1.098214 = 0.284552...
      p_b = 0.285714 / 1.098214 = 0.260162...
    """
    odds_a, odds_d, odds_b = 2.0, 3.2, 3.5
    raw_a = 1.0 / odds_a
    raw_d = 1.0 / odds_d
    raw_b = 1.0 / odds_b
    overround = raw_a + raw_d + raw_b - 1.0
    p_a = raw_a / (1.0 + overround)
    p_d = raw_d / (1.0 + overround)
    p_b = raw_b / (1.0 + overround)
    return odds_a, odds_d, odds_b, p_a, p_d, p_b
