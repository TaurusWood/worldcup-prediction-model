"""CLI entry point for WCPM-v1.

Usage::

    # Predict
    python -m wcpm input.csv -o predictions.csv                     # default: elo-poisson
    python -m wcpm input.csv -o predictions.csv --model odds        # Baseline 0
    python -m wcpm input.csv -o predictions.csv --model elo-poisson # Baseline 1

    # Evaluate (requires actual_goals_a/b and actual_result in CSV)
    python -m wcpm input.csv --evaluate
"""

import argparse
import sys

MODELS = {
    "odds": "wcpm.models.baseline_odds.BaselineOdds",
    "elo-poisson": "wcpm.models.elo_poisson.EloPoisson",
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="WCPM-v1: World Cup Match Prediction",
    )
    parser.add_argument(
        "input_csv",
        help="Path to input CSV with columns: match_id, team_a, team_b, "
             "odds_a_win, odds_draw, odds_b_win, elo_a, elo_b "
             "(+ actual_goals_a, actual_goals_b, actual_result for --evaluate)",
    )
    parser.add_argument(
        "-o", "--output",
        default="predictions.csv",
        help="Path to output CSV (default: predictions.csv; ignored with --evaluate)",
    )
    parser.add_argument(
        "-m", "--model",
        choices=list(MODELS),
        default="elo-poisson",
        help="Prediction model (default: elo-poisson; ignored with --evaluate)",
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run evaluation mode: compare Baseline 0 (odds) vs Baseline 1 (elo-poisson) "
             "and print metrics.  Input CSV MUST contain label fields "
             "(actual_goals_a, actual_goals_b, actual_result).",
    )
    args = parser.parse_args()

    # Lazy imports — keep CLI startup fast.
    from wcpm.data.io import read_matches

    try:
        records = read_matches(args.input_csv)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        sys.exit(1)

    if args.evaluate:
        _cmd_evaluate(records)
    else:
        _cmd_predict(records, args)


def _cmd_predict(records, args) -> None:
    from wcpm.data.io import write_predictions

    model = _load_model(args.model)
    predictions = model.predict(records)
    write_predictions(predictions, args.output)

    has_scores = any(r.top_score_1 for r in predictions)
    capability = "with score predictions" if has_scores else "probabilities only"
    print(f"Wrote {len(predictions)} predictions to {args.output} "
          f"({args.model}, {capability})")


def _cmd_evaluate(records) -> None:
    # Check that records have labels
    missing = [r.match_id for r in records if r.actual_result is None]
    if missing:
        print(
            f"Error: {len(missing)} record(s) missing actual_result. "
            f"First few: {missing[:3]}\n"
            f"--evaluate requires label fields in the input CSV:\n"
            f"  actual_goals_a, actual_goals_b, actual_result",
            file=sys.stderr,
        )
        sys.exit(1)

    from wcpm.evaluation.evaluate import compare_models, format_comparison

    comparison = compare_models(records)
    print(format_comparison(comparison))


def _load_model(name: str):
    """Lazy-load a model class by registered name."""
    import importlib
    mod_path, cls_name = MODELS[name].rsplit(".", 1)
    module = importlib.import_module(mod_path)
    cls = getattr(module, cls_name)
    return cls()


if __name__ == "__main__":
    main()
