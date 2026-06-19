"""Baseline 2 candidate: Market-Calibrated Hybrid.

Blends odds-implied probabilities with Elo+Poisson predictions::

    p_final = alpha * p_odds + (1 - alpha) * p_elo

Scores (top_score_*) always come from EloPoisson since odds-only models
cannot generate score distributions.

This is currently an EXPERIMENTAL model — used for calibration sweep,
not the default prediction path.
"""

from typing import List

from wcpm.data.schema import MatchRecord
from wcpm.models.elo_poisson import EloPoisson


class HybridModel:
    """Market-anchored hybrid predictor.

    Parameters
    ----------
    alpha: float in [0, 1]
        1.0 = pure odds (market implied)
        0.0 = pure elo-poisson
    """

    def __init__(self, alpha: float = 0.7):
        if not 0.0 <= alpha <= 1.0:
            raise ValueError(f"alpha must be in [0, 1], got {alpha}")
        self.alpha = alpha
        self._elo = EloPoisson()

    def predict(self, records: List[MatchRecord]) -> List[MatchRecord]:
        """Blend odds (market_implied_*) with EloPoisson predictions.

        Requires ``market_implied_*`` to be pre-computed by ``compute_fields()``.
        Mutates records in place and returns them.
        """
        # Get pure EloPoisson predictions (stored temporarily)
        self._elo.predict(records)
        # Save elo probs before overwriting
        elo_probs = [(r.p_a_win, r.p_draw, r.p_b_win) for r in records]

        a = self.alpha
        for r, (e_a, e_d, e_b) in zip(records, elo_probs):
            r.p_a_win = a * (r.market_implied_a or 0) + (1 - a) * (e_a or 0)
            r.p_draw = a * (r.market_implied_draw or 0) + (1 - a) * (e_d or 0)
            r.p_b_win = a * (r.market_implied_b or 0) + (1 - a) * (e_b or 0)
            # top_score_* already set by _elo.predict(), keep them

        return records
