"""Evaluation metrics for WCPM-v1.

All functions accept standard Python types so they are testable without
instantiating MatchRecord objects.
"""

from typing import List, Tuple


def brier_score(
    actual_results: List[str],
    probs: List[Tuple[float, float, float]],
) -> float:
    """Multi-class Brier Score for 3-class (win/draw/loss) prediction.

    ``actual_results``  – one of ``"a_win"``, ``"draw"``, ``"b_win"``.
    ``probs``           – ``(p_a_win, p_draw, p_b_win)`` for each match.

    Returns a float in [0, 2] where 0 = perfect, 2 = worst possible.
    """
    if len(actual_results) != len(probs):
        raise ValueError(
            f"Length mismatch: {len(actual_results)} results vs {len(probs)} probs"
        )

    total = 0.0
    for result, (p_a, p_d, p_b) in zip(actual_results, probs):
        if result == "a_win":
            o_a, o_d, o_b = 1.0, 0.0, 0.0
        elif result == "draw":
            o_a, o_d, o_b = 0.0, 1.0, 0.0
        elif result == "b_win":
            o_a, o_d, o_b = 0.0, 0.0, 1.0
        else:
            raise ValueError(f"Unknown actual_result: {result!r}")
        total += (o_a - p_a) ** 2 + (o_d - p_d) ** 2 + (o_b - p_b) ** 2

    return total / len(actual_results)


def accuracy_1x2(
    actual_results: List[str],
    probs: List[Tuple[float, float, float]],
) -> float:
    """Accuracy: fraction of matches where argmax(probs) matches actual.

    Returns a float in [0, 1].
    """
    if len(actual_results) != len(probs):
        raise ValueError("Length mismatch")

    correct = 0
    for result, (p_a, p_d, p_b) in zip(actual_results, probs):
        predicted = max(
            ("a_win", p_a),
            ("draw", p_d),
            ("b_win", p_b),
            key=lambda x: x[1],
        )[0]
        if predicted == result:
            correct += 1

    return correct / len(actual_results)


def upset_recall(
    actual_upset_flags: List[bool],
    predicted_upset_risks: List[float],
    threshold: float = 0.4,
) -> float:
    """What fraction of actual upsets did we flag?

    ``actual_upset_flags``   – True if the match was really an upset.
    ``predicted_upset_risks`` – model's upset_risk in [0, 1].
    ``threshold``             – risk above this value counts as "flagged".
    """
    if len(actual_upset_flags) != len(predicted_upset_risks):
        raise ValueError("Length mismatch")

    tp = sum(
        1 for flag, risk in zip(actual_upset_flags, predicted_upset_risks)
        if flag and risk >= threshold
    )
    actual_count = sum(actual_upset_flags)
    return tp / actual_count if actual_count > 0 else 0.0


def upset_precision(
    actual_upset_flags: List[bool],
    predicted_upset_risks: List[float],
    threshold: float = 0.4,
) -> float:
    """What fraction of flagged upsets were actually upsets?"""
    if len(actual_upset_flags) != len(predicted_upset_risks):
        raise ValueError("Length mismatch")

    tp = sum(
        1 for flag, risk in zip(actual_upset_flags, predicted_upset_risks)
        if flag and risk >= threshold
    )
    flagged_count = sum(1 for risk in predicted_upset_risks if risk >= threshold)
    return tp / flagged_count if flagged_count > 0 else 0.0


def assign_upset_label(
    p_a_win: float,
    p_draw: float,
    p_b_win: float,
    actual_result: str,
    actual_goals_a: int | None = None,
    actual_goals_b: int | None = None,
) -> str:
    """Assign an upset label per dataset-spec-v1.md section 2.15.

    Labels (in decreasing severity):
    - ``major_upset``: favorite prob >= 70% AND favorite lost
    - ``upset``:       favorite prob >= 60% AND favorite failed to win
    - ``near_upset``:  favorite prob >= 60% AND favorite won by exactly 1 goal
    - ``expected``:    everything else

    ``near_upset`` requires ``actual_goals_a`` and ``actual_goals_b``;
    if unavailable, it falls back to ``expected``.
    """
    # Determine favorite
    if p_a_win >= p_b_win:
        fav_prob = p_a_win
        fav_side = "a"
    else:
        fav_prob = p_b_win
        fav_side = "b"

    # Did favorite lose?
    fav_lost = (fav_side == "a" and actual_result == "b_win") or \
               (fav_side == "b" and actual_result == "a_win")
    fav_failed_to_win = fav_lost or actual_result == "draw"
    fav_won = not fav_failed_to_win

    # major_upset
    if fav_prob >= 0.70 and fav_lost:
        return "major_upset"

    # upset
    if fav_prob >= 0.60 and fav_failed_to_win:
        return "upset"

    # near_upset (requires goals)
    if fav_prob >= 0.60 and fav_won and actual_goals_a is not None and actual_goals_b is not None:
        goal_diff = abs(actual_goals_a - actual_goals_b)
        if goal_diff == 1:
            return "near_upset"

    return "expected"
