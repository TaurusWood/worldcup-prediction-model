"""CLI entry point for WCPM-v1.

Usage::

    python -m wcpm input.csv -o predictions.csv
"""

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        description="WCPM-v1: World Cup Match Prediction — Baseline 0 (odds-implied)",
    )
    parser.add_argument(
        "input_csv",
        help="Path to input CSV with columns: match_id, team_a, team_b, "
             "odds_a_win, odds_draw, odds_b_win, elo_a, elo_b",
    )
    parser.add_argument(
        "-o", "--output",
        default="predictions.csv",
        help="Path to output CSV (default: predictions.csv)",
    )
    args = parser.parse_args()

    from wcpm.data.io import read_matches, write_predictions
    from wcpm.models.baseline_odds import BaselineOdds

    try:
        records = read_matches(args.input_csv)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        sys.exit(1)

    model = BaselineOdds()
    predictions = model.predict(records)
    write_predictions(predictions, args.output)

    print(f"Wrote {len(predictions)} predictions to {args.output}")


if __name__ == "__main__":
    main()
