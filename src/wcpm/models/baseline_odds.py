"""Baseline 0: Odds-implied probability model.

No training, no features — pure overround correction on closing odds.
This is the strongest simple baseline for football match prediction.
"""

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

    Raises *ValueError* if any odds are non-positive.
    """
    if odds_a <= 0:
        raise ValueError(f"odds_a_win must be positive, got {odds_a}")
    if odds_d <= 0:
        raise ValueError(f"odds_draw must be positive, got {odds_d}")
    if odds_b <= 0:
        raise ValueError(f"odds_b_win must be positive, got {odds_b}")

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

    Usage::

        model = BaselineOdds()
        predictions = model.predict(records)
    """

    def predict(self, records: List[MatchRecord]) -> List[MatchRecord]:
        """Apply overround correction, filling ``p_a_win``, ``p_draw``, ``p_b_win``.

        The input records are mutated in place and also returned.
        """
        for r in records:
            p_a, p_d, p_b = overround_correct(
                r.odds_a_win, r.odds_draw, r.odds_b_win
            )
            r.p_a_win = p_a
            r.p_draw = p_d
            r.p_b_win = p_b
        return records
