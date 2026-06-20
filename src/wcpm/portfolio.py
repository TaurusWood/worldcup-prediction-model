"""Score portfolio generator.

Turns per-match score predictions into a small, layered set of score
combinations.  This is deliberately a selection tool, not a new model.
"""

from dataclasses import dataclass
from itertools import product
from typing import Iterable, List

from wcpm.data.io import compute_upset_risk
from wcpm.data.schema import MatchRecord
from wcpm.models.elo_poisson import expected_goals, score_probability_matrix


@dataclass(frozen=True)
class ScorePick:
    match_id: str
    score: str
    bucket: str
    probability: float


@dataclass(frozen=True)
class MatchPortfolio:
    record: MatchRecord
    main: tuple[ScorePick, ...]
    cover: tuple[ScorePick, ...]
    upset: tuple[ScorePick, ...]


@dataclass(frozen=True)
class PortfolioCombination:
    picks: tuple[ScorePick, ...]
    probability: float


def build_match_portfolio(record: MatchRecord) -> MatchPortfolio:
    """Build main / cover / upset score picks for one match."""
    ranked = _ranked_scores(record)
    favorite = _favorite_side(record)
    risk = compute_upset_risk(record.p_a_win or 0, record.p_draw or 0, record.p_b_win or 0)

    if favorite is None:
        main = _first_n(ranked, 2, bucket="main", match_id=record.match_id)
        cover = _first_n(_exclude_scores(ranked, main), 1, bucket="cover", match_id=record.match_id)
        upset: list[ScorePick] = []
    else:
        favorite_scores = [item for item in ranked if _outcome(item[0]) == favorite]
        draw_scores = [item for item in ranked if _outcome(item[0]) == "draw"]
        underdog_scores = [
            item for item in ranked
            if _outcome(item[0]) not in (favorite, "draw")
        ]
        main = _first_n(favorite_scores, 2, bucket="main", match_id=record.match_id)
        cover = _first_n(draw_scores, 1, bucket="cover", match_id=record.match_id)
        upset = (
            _first_n(underdog_scores, 1, bucket="upset", match_id=record.match_id)
            if risk >= 0.25 else []
        )

    return MatchPortfolio(
        record=record,
        main=tuple(main),
        cover=tuple(cover),
        upset=tuple(upset),
    )


def build_portfolios(records: Iterable[MatchRecord]) -> list[MatchPortfolio]:
    return [build_match_portfolio(record) for record in records]


def optimize_combinations(
    portfolios: list[MatchPortfolio],
    max_combinations: int = 16,
    upset_threshold: float = 0.25,
) -> list[PortfolioCombination]:
    """Select the strongest score combinations under a small risk budget."""
    if max_combinations <= 0:
        raise ValueError("max_combinations must be positive")

    pools = [tuple(_dedupe_picks((*p.main, *p.cover, *p.upset))) for p in portfolios]
    if not pools or any(not pool for pool in pools):
        return []

    candidates = sorted(
        (_make_combination(combo) for combo in product(*pools)),
        key=lambda combo: combo.probability,
        reverse=True,
    )
    selected = candidates[:max_combinations]
    selected = _ensure_risk_coverage(selected, candidates, portfolios, max_combinations, upset_threshold)
    return sorted(selected, key=lambda combo: combo.probability, reverse=True)


def format_portfolio(
    records: list[MatchRecord],
    max_balanced: int = 16,
    max_protected: int = 20,
    max_optimized: int = 16,
) -> str:
    """Render a layered score portfolio as Markdown text."""
    portfolios = build_portfolios(records)
    lines: list[str] = [
        "# Score Portfolio",
        "",
        "This report compresses score choices into three layers: main picks, draw cover, and upset protection.",
        "",
        "## Per-Match Picks",
        "",
    ]

    for portfolio in portfolios:
        r = portfolio.record
        risk = compute_upset_risk(r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0)
        lines.append(f"### {r.team_a} vs {r.team_b}")
        lines.append(f"- Win probabilities: {r.team_a} {r.p_a_win:.1%}, draw {r.p_draw:.1%}, {r.team_b} {r.p_b_win:.1%}")
        lines.append(f"- Upset risk: {risk:.1%}")
        lines.append(f"- Main: {_format_picks(portfolio.main)}")
        lines.append(f"- Cover: {_format_picks(portfolio.cover)}")
        lines.append(f"- Upset protection: {_format_picks(portfolio.upset)}")
        lines.append("")

    lines.extend([
        "## Optimized Portfolio",
        "",
        f"Top {max_optimized} combinations by score probability, with high-risk matches forced to keep at least one cover/upset path.",
        "",
    ])
    optimized = optimize_combinations(portfolios, max_combinations=max_optimized)
    lines.extend(_format_optimized_combos(optimized))

    lines.extend([
        "",
        "## Combination Plans",
        "",
        "### Conservative",
        "",
    ])
    conservative = _first_pick_combos(portfolios)
    lines.extend(_format_combos(conservative, limit=1))

    lines.extend([
        "",
        "### Balanced",
        "",
    ])
    balanced = _combo_grid([p.main for p in portfolios], max_balanced)
    lines.extend(_format_combos(balanced, limit=max_balanced))

    lines.extend([
        "",
        "### Upset-Protected",
        "",
    ])
    protected_pools = []
    for p in portfolios:
        pool = list(p.main[:1]) + list(p.cover) + list(p.upset)
        protected_pools.append(tuple(_dedupe_picks(pool)))
    protected = _combo_grid(protected_pools, max_protected)
    lines.extend(_format_combos(protected, limit=max_protected))

    lines.extend([
        "",
        "## Notes",
        "",
        "- Conservative uses the first main pick from each match.",
        "- Balanced uses main picks only and caps the grid at 16 combinations.",
        "- Upset-protected adds draw cover and underdog-win protection only where useful.",
        "- Optimized ranks combinations by independent Elo score probabilities; use it for pruning, not as a guaranteed betting edge.",
    ])
    return "\n".join(lines)


def _ranked_scores(record: MatchRecord) -> list[tuple[str, float]]:
    lambda_a, lambda_b = expected_goals(record.elo_a, record.elo_b)
    matrix = score_probability_matrix(lambda_a, lambda_b)
    ranked = sorted(matrix.items(), key=lambda kv: kv[1], reverse=True)
    return [(f"{a}-{b}", prob) for (a, b), prob in ranked]


def _favorite_side(record: MatchRecord) -> str | None:
    p_a = record.p_a_win or 0
    p_b = record.p_b_win or 0
    fav = max(p_a, p_b)
    if fav < 0.60:
        return None
    return "a" if p_a >= p_b else "b"


def _outcome(score: str) -> str:
    a, b = _parse_score(score)
    if a > b:
        return "a"
    if b > a:
        return "b"
    return "draw"


def _parse_score(score: str) -> tuple[int, int]:
    left, right = score.split("-", 1)
    return int(left), int(right)


def _first_n(items: list[tuple[str, float]], n: int, bucket: str, match_id: str) -> list[ScorePick]:
    return [ScorePick(match_id, score, bucket, prob) for score, prob in items[:n]]


def _exclude_scores(items: list[tuple[str, float]], picks: Iterable[ScorePick]) -> list[tuple[str, float]]:
    excluded = {pick.score for pick in picks}
    return [(score, prob) for score, prob in items if score not in excluded]


def _dedupe_picks(picks: Iterable[ScorePick]) -> list[ScorePick]:
    seen: set[str] = set()
    result: list[ScorePick] = []
    for pick in picks:
        if pick.score in seen:
            continue
        seen.add(pick.score)
        result.append(pick)
    return result


def _format_picks(picks: Iterable[ScorePick]) -> str:
    picks = list(picks)
    if not picks:
        return "none"
    return ", ".join(f"`{pick.score}` ({pick.probability:.1%})" for pick in picks)


def _first_pick_combos(portfolios: list[MatchPortfolio]) -> list[tuple[ScorePick, ...]]:
    combo: list[ScorePick] = []
    for portfolio in portfolios:
        pool = portfolio.main or portfolio.cover or portfolio.upset
        if pool:
            combo.append(pool[0])
    return [tuple(combo)] if combo else []


def _make_combination(picks: tuple[ScorePick, ...]) -> PortfolioCombination:
    probability = 1.0
    for pick in picks:
        probability *= pick.probability
    return PortfolioCombination(picks=picks, probability=probability)


def _ensure_risk_coverage(
    selected: list[PortfolioCombination],
    candidates: list[PortfolioCombination],
    portfolios: list[MatchPortfolio],
    max_combinations: int,
    upset_threshold: float,
) -> list[PortfolioCombination]:
    selected = list(selected)
    selected_keys = {_combo_key(combo) for combo in selected}

    for portfolio in portfolios:
        risk = compute_upset_risk(
            portfolio.record.p_a_win or 0,
            portfolio.record.p_draw or 0,
            portfolio.record.p_b_win or 0,
        )
        if risk < upset_threshold or not (portfolio.cover or portfolio.upset):
            continue
        if _has_protection_for_match(selected, portfolio.record.match_id):
            continue

        replacement = next(
            (
                combo for combo in candidates
                if _combo_key(combo) not in selected_keys
                and _combo_has_protection(combo, portfolio.record.match_id)
            ),
            None,
        )
        if replacement is None:
            continue

        if len(selected) < max_combinations:
            selected.append(replacement)
        else:
            weakest_idx = min(range(len(selected)), key=lambda idx: selected[idx].probability)
            selected_keys.discard(_combo_key(selected[weakest_idx]))
            selected[weakest_idx] = replacement
        selected_keys.add(_combo_key(replacement))

    return selected


def _has_protection_for_match(combos: list[PortfolioCombination], match_id: str) -> bool:
    return any(_combo_has_protection(combo, match_id) for combo in combos)


def _combo_has_protection(combo: PortfolioCombination, match_id: str) -> bool:
    return any(
        pick.match_id == match_id and pick.bucket in ("cover", "upset")
        for pick in combo.picks
    )


def _combo_key(combo: PortfolioCombination) -> tuple[tuple[str, str], ...]:
    return tuple((pick.match_id, pick.score) for pick in combo.picks)


def _combo_grid(pools: list[tuple[ScorePick, ...]], max_items: int) -> list[tuple[ScorePick, ...]]:
    if not pools or any(not pool for pool in pools):
        return []
    combos: list[tuple[ScorePick, ...]] = []
    for combo in product(*pools):
        combos.append(combo)
        if len(combos) >= max_items:
            break
    return combos


def _format_combos(combos: list[tuple[ScorePick, ...]], limit: int) -> list[str]:
    if not combos:
        return ["No combinations available."]
    lines: list[str] = []
    for idx, combo in enumerate(combos[:limit], 1):
        scoreline = " / ".join(pick.score for pick in combo)
        lines.append(f"{idx}. {scoreline}")
    return lines


def _format_optimized_combos(combos: list[PortfolioCombination]) -> list[str]:
    if not combos:
        return ["No optimized combinations available."]
    lines: list[str] = []
    for idx, combo in enumerate(combos, 1):
        scoreline = " / ".join(pick.score for pick in combo.picks)
        layers = " / ".join(pick.bucket for pick in combo.picks)
        lines.append(
            f"{idx}. {scoreline} | score_prob={combo.probability:.4%} | layers={layers}"
        )
    return lines
