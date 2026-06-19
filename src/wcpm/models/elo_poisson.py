"""Baseline 1: Elo + independent Poisson model.

Converts Elo ratings to expected goals (λ), then generates the full score
probability matrix via independent Poisson distributions.  This is the
first model in the pipeline that can output score predictions (top_score_*).

Scope (deliberately narrow):
- Uses ONLY elo_a, elo_b from MatchRecord
- Does NOT use market_implied_*, squad value, injuries, tactics, or incentives
- Goal: score distribution capability, not beating the odds baseline
"""

import math
from typing import List, Tuple

from scipy.stats import poisson

from wcpm.data.schema import MatchRecord

# ---------------------------------------------------------------------------
# Tunable parameters
# ---------------------------------------------------------------------------
# These are fixed for now; calibration against historical data comes later.

DEFAULT_BASE_GOALS = 1.2       # expected goals per team at equal Elo
DEFAULT_ELO_SCALE = 800.0      # Elo sensitivity (higher = less sensitive)
DEFAULT_MAX_GOALS = 8          # Poisson truncation point


# ---------------------------------------------------------------------------
# Core math
# ---------------------------------------------------------------------------

def expected_goals(
    elo_a: float,
    elo_b: float,
    base_goals: float = DEFAULT_BASE_GOALS,
    elo_scale: float = DEFAULT_ELO_SCALE,
) -> Tuple[float, float]:
    """Convert Elo ratings to expected goals per team.

    Uses a symmetric exponential model::

        λ_a = base_goals * exp(+elo_diff / elo_scale)
        λ_b = base_goals * exp(-elo_diff / elo_scale)

    At equal Elo each side expects ``base_goals``; a 200-point gap gives
    roughly λ_a ≈ 1.54, λ_b ≈ 0.93 (with defaults).
    """
    elo_diff = elo_a - elo_b
    λ_a = base_goals * math.exp(elo_diff / elo_scale)
    λ_b = base_goals * math.exp(-elo_diff / elo_scale)
    return λ_a, λ_b


def score_probability_matrix(
    λ_a: float,
    λ_b: float,
    max_goals: int = DEFAULT_MAX_GOALS,
) -> dict:
    """Build the joint score probability matrix.

    Returns ``{(goals_a, goals_b): probability}`` for all combinations up to
    *max_goals*.  Probabilities are NOT renormalised — the truncated tail is
    handled by ``match_outcomes()``.
    """
    matrix: dict = {}
    for i in range(max_goals + 1):
        p_i = poisson.pmf(i, λ_a)
        for j in range(max_goals + 1):
            matrix[(i, j)] = p_i * poisson.pmf(j, λ_b)
    return matrix


def match_outcomes(
    matrix: dict,
) -> Tuple[float, float, float]:
    """Extract P(A win), P(draw), P(B win) from a score matrix.

    Normalises to 1.0 to account for the truncated Poisson tail.
    """
    p_a = sum(p for (i, j), p in matrix.items() if i > j)
    p_d = sum(p for (i, j), p in matrix.items() if i == j)
    p_b = sum(p for (i, j), p in matrix.items() if i < j)
    total = p_a + p_d + p_b
    if total > 0:
        p_a /= total
        p_d /= total
        p_b /= total
    return p_a, p_d, p_b


def top_scores(
    matrix: dict,
    n: int = 3,
) -> List[str]:
    """Return the *n* most probable scorelines, e.g. ``["1-0", "2-0", "1-1"]``."""
    sorted_items = sorted(matrix.items(), key=lambda kv: kv[1], reverse=True)
    return [f"{i}-{j}" for (i, j), _ in sorted_items[:n]]


# ---------------------------------------------------------------------------
# Model class
# ---------------------------------------------------------------------------

class EloPoisson:
    """Elo → Poisson score-distribution model.

    Usage::

        model = EloPoisson(base_goals=1.2, elo_scale=800.0)
        predictions = model.predict(records)
        # Each record now has p_a_win, p_draw, p_b_win, top_score_1/2/3 filled.
    """

    def __init__(
        self,
        base_goals: float = DEFAULT_BASE_GOALS,
        elo_scale: float = DEFAULT_ELO_SCALE,
        max_goals: int = DEFAULT_MAX_GOALS,
    ):
        if base_goals <= 0:
            raise ValueError(f"base_goals must be positive, got {base_goals}")
        if elo_scale <= 0:
            raise ValueError(f"elo_scale must be positive, got {elo_scale}")
        if max_goals < 3:
            raise ValueError(f"max_goals must be at least 3, got {max_goals}")

        self.base_goals = base_goals
        self.elo_scale = elo_scale
        self.max_goals = max_goals

    def predict(self, records: List[MatchRecord]) -> List[MatchRecord]:
        """Generate full predictions for each match record.

        Fills ``p_a_win``, ``p_draw``, ``p_b_win``, ``top_score_1/2/3``.
        Mutates records in place and returns them.
        """
        for r in records:
            λ_a, λ_b = expected_goals(
                r.elo_a, r.elo_b,
                base_goals=self.base_goals,
                elo_scale=self.elo_scale,
            )
            matrix = score_probability_matrix(λ_a, λ_b, self.max_goals)
            r.p_a_win, r.p_draw, r.p_b_win = match_outcomes(matrix)
            r.top_score_1, r.top_score_2, r.top_score_3 = top_scores(matrix, 3)
        return records
