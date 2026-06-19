"""Simple text input parser — OCR-friendly, no CSV required.

Accepts plain text like::

    Argentina 1.18 / 7.00 / 15.00 SaudiArabia
    Mexico vs Poland  2.40  3.10  3.00

Elo is auto-matched from ``data/elo/elo_2026.csv``.
"""

import csv
import re
from pathlib import Path
from typing import Dict, List, Optional

from wcpm.data.schema import MatchRecord, compute_fields

_ELO_PATH = Path(__file__).parent.parent.parent.parent / "data" / "elo" / "elo_2026.csv"


def _load_elo_table(path: Optional[Path] = None) -> Dict[str, float]:
    """Load team→elo lookup from CSV."""
    path = path or _ELO_PATH
    table: Dict[str, float] = {}
    if not path.exists():
        return table
    with open(path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            name = row["team"].strip()
            elo = float(row["elo"])
            table[name] = elo
            # Also register without spaces
            table[name.replace(" ", "")] = elo
    return table


def _lookup_elo(name: str, table: Dict[str, float]) -> float:
    """Match team name to Elo, with fuzzy fallback."""
    # Exact match
    if name in table:
        return table[name]
    # Case-insensitive
    name_lower = name.lower()
    for k, v in table.items():
        if k.lower() == name_lower:
            return v
    # Substring match (team name contains input)
    for k, v in table.items():
        if name_lower in k.lower() or k.lower() in name_lower:
            return v
    raise KeyError(
        f"Team '{name}' not found in Elo table. "
        f"Available: {sorted(table.keys())[:10]}..."
    )


def parse_text(text: str, elo_path: Optional[Path] = None) -> List[MatchRecord]:
    """Parse OCR-friendly text into MatchRecord objects.

    Supported formats (per line)::

        TeamA 1.18/7.00/15.00 TeamB          # odds between teams
        TeamA vs TeamB  1.44  4.33  7.00    # "vs" + odds at end
        TeamA 1.50 4.00 6.50 TeamB           # space-separated

    Elo is auto-matched from the lookup table.
    """
    elo_table = _load_elo_table(elo_path)
    records: List[MatchRecord] = []
    # Normalize: replace "/" with space for odds parsing
    has_vs = re.compile(r"\bvs\b", re.IGNORECASE)

    for line_num, raw_line in enumerate(text.strip().splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue

        # Split on "vs" if present
        if has_vs.search(line):
            # Format: TeamA vs TeamB  odds_a odds_d odds_b
            parts = has_vs.split(line, maxsplit=1)
            team_a = parts[0].strip()
            rest = parts[1].strip()
            # rest = "TeamB  odds_a odds_d odds_b"
            # Find where team name ends and odds begin
            rest_tokens = rest.split()
            # team_b is the first token(s) until we hit a number
            # Simple heuristic: last 3 tokens are odds, everything before is team_b
            if len(rest_tokens) >= 4:
                odds_strs = rest_tokens[-3:]
                team_b = " ".join(rest_tokens[:-3])
            else:
                raise ValueError(
                    f"Line {line_num}: 'vs' format needs at least 4 tokens after 'vs' "
                    f"(team_b + 3 odds), got: {raw_line!r}"
                )
        else:
            # Format: TeamA  odds_a odds_d odds_b  TeamB
            # Replace "/" with space, then split
            normalized = line.replace("/", " ")
            tokens = re.sub(r"\s+", " ", normalized).strip().split()
            if len(tokens) < 5:
                raise ValueError(
                    f"Line {line_num}: expected at least 5 tokens "
                    f"(TeamA odds_a odds_d odds_b TeamB), "
                    f"got {len(tokens)}: {raw_line!r}"
                )
            team_a = tokens[0]
            odds_strs = tokens[1:4]
            team_b = " ".join(tokens[4:])

        if len(odds_strs) != 3:
            raise ValueError(
                f"Line {line_num}: expected 3 odds values, got {odds_strs}"
            )

        odds_a_str, odds_d_str, odds_b_str = odds_strs

        # Match IDs
        match_id = f"LIVE_{line_num:03d}_{team_a}v{team_b}"

        # Resolve Elo
        elo_a = _lookup_elo(team_a, elo_table)
        elo_b = _lookup_elo(team_b, elo_table)

        record = MatchRecord(
            match_id=match_id,
            team_a=team_a,
            team_b=team_b,
            odds_a_win=float(odds_a_str),
            odds_draw=float(odds_d_str),
            odds_b_win=float(odds_b_str),
            elo_a=elo_a,
            elo_b=elo_b,
        )
        compute_fields(record)
        records.append(record)

    return records
