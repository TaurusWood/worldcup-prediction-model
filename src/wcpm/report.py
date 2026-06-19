"""Human-readable prediction report generator.

Produces a Markdown report from model predictions, suitable for reading
in a terminal, sharing, or archiving.
"""

from typing import List

from wcpm.data.schema import MatchRecord
from wcpm.data.io import compute_upset_risk


def generate_report(
    records: List[MatchRecord],
    model_name: str = "MarketEloScore",
    title: str = "World Cup 2026 — Match Prediction Report",
) -> str:
    """Generate a Markdown prediction report.

    Each match gets a formatted block with probabilities, top scores,
    upset risk, and a one-line verdict.
    """
    lines: List[str] = []
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"**Model**: `{model_name}`  ")
    lines.append(f"**Matches**: {len(records)}  ")
    lines.append(f"**Generated**: _auto-generated before kickoff_  ")
    lines.append("")
    lines.append("---")
    lines.append("")

    for r in records:
        lines.extend(_match_block(r))
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## Model Notes")
    lines.append("")
    lines.append("- **1X2 probabilities**: derived from betting market closing odds (overround-corrected).")
    lines.append("- **Score predictions**: Elo + independent Poisson model (Baseline 1).")
    lines.append("- **Upset risk**: probability the betting favorite fails to win.  ")
    lines.append("  Only reported when a clear favorite exists (implied probability ≥ 60%).")
    lines.append("- **Top 3 scores**: most probable scorelines from the Poisson distribution.")
    lines.append("")
    lines.append("*This is an entertainment-oriented prediction tool, not professional betting advice.*")

    return "\n".join(lines)


def _match_block(r: MatchRecord) -> List[str]:
    """Format one match as a Markdown block."""
    p_a = r.p_a_win or 0
    p_d = r.p_draw or 0
    p_b = r.p_b_win or 0
    risk = compute_upset_risk(p_a, p_d, p_b)

    # Verdict
    if p_a > p_b and p_a > p_d:
        fav, fav_p, dog, dog_p = r.team_a, p_a, r.team_b, p_b
        verdict = f"**{fav}** favored ({fav_p:.1%})"
    elif p_b > p_a and p_b > p_d:
        fav, fav_p, dog, dog_p = r.team_b, p_b, r.team_a, p_a
        verdict = f"**{fav}** favored ({fav_p:.1%})"
    else:
        verdict = f"Toss-up — draw most likely ({p_d:.1%})"

    # Upset risk level
    if risk >= 0.30:
        risk_level = "🔴 HIGH"
    elif risk >= 0.20:
        risk_level = "🟡 MEDIUM"
    elif risk > 0:
        risk_level = "🟢 LOW"
    else:
        risk_level = "⚪ no clear favorite"

    lines = [
        f"### {r.match_id}",
        f"**{r.team_a}** vs **{r.team_b}**",
        "",
        f"| Outcome | Probability |",
        f"|---------|:-----------:|",
        f"| {r.team_a} win | {p_a:.1%} |",
        f"| Draw | {p_d:.1%} |",
        f"| {r.team_b} win | {p_b:.1%} |",
        "",
        f"**Verdict**: {verdict}  ",
        f"**Upset risk**: {risk:.1%}  {risk_level}  ",
    ]

    # Score predictions
    if r.top_score_1:
        scores = "  ".join(
            f"`{s}`" for s in (r.top_score_1, r.top_score_2, r.top_score_3)
            if s
        )
        lines.append(f"**Top 3 scores**: {scores}")

    # Elo context
    if r.elo_diff is not None:
        lines.append(f"**Elo diff**: {r.elo_diff:+.0f}  ({r.elo_a:.0f} vs {r.elo_b:.0f})")

    return lines
