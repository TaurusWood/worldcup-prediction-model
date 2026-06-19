"""Production v0: MarketEloScoreModel.

Evidence-backed blend that reflects all diagnostic findings (D017–D019):

    - 1X2 probabilities  → market implied (odds) — strongest signal
    - Score Top 3        → EloPoisson — 35.4% hit rate, +6.3% over naive
    - Upset risk         → derived from market probabilities

This is the DEFAULT prediction model — no experimental flags needed.
"""

from typing import List

from wcpm.data.schema import MatchRecord
from wcpm.models.elo_poisson import EloPoisson


class MarketEloScoreModel:
    """Production prediction model.

    - ``p_a_win / p_draw / p_b_win`` from ``market_implied_*`` (odds)
    - ``top_score_1 / 2 / 3`` from EloPoisson (score distribution)
    - ``upset_risk`` computed downstream from market probs

    Requires ``market_implied_*`` pre-computed by ``compute_fields()``.

    Usage::

        model = MarketEloScoreModel()
        predictions = model.predict(records)
    """

    def __init__(self):
        self._elo = EloPoisson()

    def predict(self, records: List[MatchRecord]) -> List[MatchRecord]:
        """Fill all prediction fields.  Mutates records in place."""
        # 1. Get score distribution from EloPoisson
        self._elo.predict(records)
        # Save scores before overwriting
        saved_scores = [
            (r.top_score_1, r.top_score_2, r.top_score_3) for r in records
        ]

        # 2. Overwrite 1X2 probabilities with market implied
        for r, (s1, s2, s3) in zip(records, saved_scores):
            r.p_a_win = r.market_implied_a
            r.p_draw = r.market_implied_draw
            r.p_b_win = r.market_implied_b
            r.top_score_1 = s1
            r.top_score_2 = s2
            r.top_score_3 = s3

        return records
