"""CSV I/O for WCPM-v1 match data."""

import csv
from pathlib import Path
from typing import List

from wcpm.data.schema import INPUT_FIELDS, LABEL_FIELDS, MatchRecord, compute_fields, validate_dataset

# Columns that appear in the prediction output CSV.
_OUTPUT_COLUMNS = [
    "match_id",
    "team_a",
    "team_b",
    "p_a_win",
    "p_draw",
    "p_b_win",
    "upset_risk",
    "top_score_1",
    "top_score_2",
    "top_score_3",
]

# Threshold: only report upset_risk when a clear favorite exists.
_FAVORITE_THRESHOLD = 0.60


def compute_upset_risk(p_a_win: float, p_draw: float, p_b_win: float) -> float:
    """Compute upset risk: probability the favorite does NOT win.

    Upset risk = 1 - favorite_win_prob, where favorite is the team with
    the higher win probability (draw excluded).  Returns 0.0 when no team
    reaches the favorite threshold (i.e., the match is too balanced to
    have a meaningful "upset").

    This matches the project's definition: upset = "the favorite failed
    to win", not general prediction uncertainty.
    """
    fav_prob = max(p_a_win, p_b_win)
    if fav_prob < _FAVORITE_THRESHOLD:
        return 0.0
    return 1.0 - fav_prob


def read_matches(path: str | Path) -> List[MatchRecord]:
    """Read match data from CSV, returning validated MatchRecord objects.

    The CSV must contain at least the columns listed in ``INPUT_FIELDS``.
    Extra columns (e.g. label fields) are accepted silently so that the
    same file can be used for both prediction and evaluation.

    Raises *ValueError* if required columns are missing.
    """
    path = Path(path)
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        columns = reader.fieldnames or []

    # Check required columns
    missing = [c for c in INPUT_FIELDS if c not in columns]
    if missing:
        raise ValueError(
            f"Input CSV is missing required columns: {missing}\n"
            f"Required: {list(INPUT_FIELDS)}"
        )

    records: List[MatchRecord] = []
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            record = _row_to_record(row)
            compute_fields(record)
            records.append(record)

    # Batch validation
    errors = validate_dataset(records)
    if errors:
        raise ValueError(
            f"Validation failed with {len(errors)} error(s):\n" +
            "\n".join(f"  - {e}" for e in errors)
        )

    return records


def write_predictions(records: List[MatchRecord], path: str | Path) -> None:
    """Write prediction results to CSV.

    ``top_score_*`` columns are populated when the model supports score
    distribution (Baseline 1+); left empty for Baseline 0.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=_OUTPUT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for r in records:
            upset_risk = compute_upset_risk(
                r.p_a_win or 0, r.p_draw or 0, r.p_b_win or 0
            )
            writer.writerow({
                "match_id": r.match_id,
                "team_a": r.team_a,
                "team_b": r.team_b,
                "p_a_win": f"{r.p_a_win:.6f}",
                "p_draw": f"{r.p_draw:.6f}",
                "p_b_win": f"{r.p_b_win:.6f}",
                "upset_risk": f"{upset_risk:.6f}",
                "top_score_1": r.top_score_1 or "",
                "top_score_2": r.top_score_2 or "",
                "top_score_3": r.top_score_3 or "",
            })


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _row_to_record(row: dict) -> MatchRecord:
    """Convert a CSV row dict to a MatchRecord.

    Handles type coercion: odds and elo -> float, actual_goals -> int.
    Missing optional fields are left as None.
    """
    def _opt_float(key: str) -> float | None:
        val = row.get(key, "").strip()
        return float(val) if val else None

    def _opt_int(key: str) -> int | None:
        val = row.get(key, "").strip()
        return int(val) if val else None

    def _opt_str(key: str) -> str | None:
        val = row.get(key, "").strip()
        return val if val else None

    return MatchRecord(
        # Required input fields
        match_id=row["match_id"].strip(),
        team_a=row["team_a"].strip(),
        team_b=row["team_b"].strip(),
        odds_a_win=float(row["odds_a_win"]),
        odds_draw=float(row["odds_draw"]),
        odds_b_win=float(row["odds_b_win"]),
        elo_a=float(row["elo_a"]),
        elo_b=float(row["elo_b"]),
        # Optional label fields
        actual_goals_a=_opt_int("actual_goals_a"),
        actual_goals_b=_opt_int("actual_goals_b"),
        actual_result=_opt_str("actual_result"),
        upset_label=_opt_str("upset_label"),
    )
