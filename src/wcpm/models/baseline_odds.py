"""Baseline 0: Odds-implied probability model.

No training, no features — pure overround correction on closing odds.
This is the strongest simple baseline for football match prediction.
"""

import math
from typing import List, Tuple

from wcpm.data.schema import MatchRecord


def overround_correct(
    odds_a: float, odds_d: float, odds_b: float
) -> Tuple[float, float, float]:
    """Remove the bookmaker's overround from decimal odds.

    Formula (from dataset-spec-v1.md)::

        raw_x    = 1 / odds_x
        overround = raw_a + raw_d + raw_b - 1
        p_x      = raw_x / (1 + overround)

    Returns ``(p_a_win, p_draw, p_b_win)`` where the three values sum to 1.

    Raises *ValueError* if any odds are non-positive, NaN, or infinite.
    """
    for name, val in [("odds_a_win", odds_a), ("odds_draw", odds_d), ("odds_b_win", odds_b)]:
        if val is None:
            raise ValueError(f"{name} must not be None")
        if math.isnan(val):
            raise ValueError(f"{name} must not be NaN")
        if math.isinf(val):
            raise ValueError(f"{name} must not be infinite")
        if val <= 0:
            raise ValueError(f"{name} must be positive, got {val}")

    raw_a = 1.0 / odds_a
    raw_d = 1.0 / odds_d
    raw_b = 1.0 / odds_b
    overround = raw_a + raw_d + raw_b - 1.0
    p_a = raw_a / (1.0 + overround)
    p_d = raw_d / (1.0 + overround)
    p_b = raw_b / (1.0 + overround)

    return p_a, p_d, p_b


class BaselineOdds:
    """Deterministic odds-implied probability model.

    Copies ``market_implied_*`` (input features) to ``p_*`` (model output).
    For Baseline 0 these are identical; future models will diverge.

    Usage::

        model = BaselineOdds()
        predictions = model.predict(records)
    """

    def predict(self, records: List[MatchRecord]) -> List[MatchRecord]:
        """Apply overround correction, filling ``p_a_win``, ``p_draw``, ``p_b_win``.

        The input records are mutated in place and also returned.
        Requires ``market_implied_*`` to be pre-computed by ``compute_fields()``.
        """
        for r in records:
            # Baseline 0: model output = market implied (no adjustment yet)
            r.p_a_win = r.market_implied_a
            r.p_draw = r.market_implied_draw
            r.p_b_win = r.market_implied_b
        return records
