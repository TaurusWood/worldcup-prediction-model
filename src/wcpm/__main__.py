"""CLI entry point for WCPM-v1.

Usage::

    # Predict
    python -m wcpm input.csv -o predictions.csv                     # default: market-elo
    python -m wcpm input.csv -o predictions.csv --model odds        # Baseline 0
    python -m wcpm input.csv -o predictions.csv --model elo-poisson # Baseline 1

    # Evaluate (requires actual_goals_a/b and actual_result in CSV)
    python -m wcpm input.csv --evaluate

    # Simple text input (no CSV needed — OCR-friendly)
    python -m wcpm matches.txt --text

    # Audit (per-match upset error diagnosis + summary)
    python -m wcpm input.csv --audit -o audit.csv

    # Calibrate (alpha sweep: find optimal odds/elo blend)
    python -m wcpm input.csv --calibrate

    # Score portfolio (layered score combinations)
    python -m wcpm input.csv --portfolio portfolio.md
"""

import argparse
import sys

MODELS = {
    "market-elo": "wcpm.models.market_elo_score.MarketEloScoreModel",
    "elo-poisson": "wcpm.models.elo_poisson.EloPoisson",
    "odds": "wcpm.models.baseline_odds.BaselineOdds",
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
        help="Path to output CSV (default: predictions.csv)",
    )
    parser.add_argument(
        "-r", "--report",
        default=None,
        help="Also write a human-readable Markdown report to this path",
    )
    parser.add_argument(
        "--portfolio",
        nargs="?",
        const="-",
        default=None,
        help="Generate layered score-combination portfolio. Pass a path, or '-' / no value for stdout.",
    )
    parser.add_argument(
        "--portfolio-max",
        type=int,
        default=16,
        help="Maximum optimized score combinations to show in --portfolio output (default: 16).",
    )
    parser.add_argument(
        "-m", "--model",
        choices=list(MODELS),
        default="market-elo",
        help="Prediction model (default: market-elo; ignored with --evaluate)",
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run evaluation mode: compare Baseline 0 (odds) vs Baseline 1 (elo-poisson) "
             "and print metrics.  Input CSV MUST contain label fields "
             "(actual_goals_a, actual_goals_b, actual_result).",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Run upset error audit: per-match odds vs elo comparison + aggregate summary. "
             "Writes per-match CSV to --output and prints summary to stdout. "
             "Input CSV MUST contain label fields.",
    )
    parser.add_argument(
        "--calibrate",
        action="store_true",
        help="Run alpha sweep (0.0–1.0): blend odds/elo at each alpha and report metrics. "
             "Finds the optimal market-anchored hybrid. Input CSV MUST contain label fields.",
    )
    parser.add_argument(
        "--text",
        action="store_true",
        help="Parse input as plain text (not CSV). Format per line: "
             "TeamA odds_a/odds_d/odds_b TeamB. Elo auto-matched from lookup table.",
    )
    args = parser.parse_args()
    if args.portfolio_max <= 0:
        parser.error("--portfolio-max must be positive")

    # Lazy imports — keep CLI startup fast.

    if args.text:
        records = _read_text_input(args.input_csv)
    else:
        from wcpm.data.io import read_matches
        try:
            records = read_matches(args.input_csv)
        except (FileNotFoundError, ValueError) as exc:
            print(f"Error reading input: {exc}", file=sys.stderr)
            sys.exit(1)

    if args.calibrate:
        _cmd_calibrate(records)
    elif args.audit:
        _cmd_audit(records, args)
    elif args.evaluate:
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

    if args.report:
        from wcpm.report import generate_report
        md = generate_report(predictions, model_name=args.model)
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(md)
        print(f"Wrote Markdown report to {args.report}")

    if args.portfolio:
        from wcpm.portfolio import format_portfolio
        text = format_portfolio(predictions, max_optimized=args.portfolio_max)
        if args.portfolio == "-":
            print(text)
        else:
            with open(args.portfolio, "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"Wrote score portfolio to {args.portfolio}")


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


def _cmd_audit(records, args) -> None:
    # Check labels
    missing = [r.match_id for r in records if r.actual_result is None]
    if missing:
        print(
            f"Error: {len(missing)} record(s) missing actual_result.\n"
            f"--audit requires label fields in the input CSV.",
            file=sys.stderr,
        )
        sys.exit(1)

    from wcpm.evaluation.audit import run_audit, write_audit_csv, summarize, format_summary

    rows = run_audit(records)
    write_audit_csv(rows, args.output)
    stats = summarize(rows)

    print(format_summary(stats))
    print(f"\nPer-match audit written to {args.output}")


def _cmd_calibrate(records) -> None:
    missing = [r.match_id for r in records if r.actual_result is None]
    if missing:
        print(
            f"Error: {len(missing)} record(s) missing actual_result.\n"
            f"--calibrate requires label fields in the input CSV.",
            file=sys.stderr,
        )
        sys.exit(1)

    from wcpm.evaluation.calibration import alpha_sweep, format_sweep, find_best

    results = alpha_sweep(records)
    print(format_sweep(results))

    best_brier = find_best(results, "brier")
    best_upset = find_best(results, "upset_recall", lower_is_better=False)
    print(f"\nBest Brier:       alpha={best_brier['alpha']:.2f}  ({best_brier['brier']:.4f})")
    print(f"Best Upset Recall: alpha={best_upset['alpha']:.2f}  ({best_upset['upset_recall']:.4f})")
    if best_brier["alpha"] > 0.90:
        print("\n→ alpha close to 1.0: odds dominates. Elo is best used for score generation only.")
    elif best_brier["alpha"] < 0.10:
        print("\n→ alpha close to 0.0: elo alone is sufficient. Odds adds little.")
    else:
        print(f"\n→ Optimal blend at alpha={best_brier['alpha']:.2f}: market anchor + elo signal both contribute.")


def _read_text_input(path: str):
    """Read plain-text match data, auto-matching Elo from lookup table."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    from wcpm.data.text_input import parse_text
    try:
        return parse_text(text)
    except (ValueError, KeyError) as exc:
        print(f"Error parsing text input: {exc}", file=sys.stderr)
        sys.exit(1)


def _load_model(name: str):
    """Lazy-load a model class by registered name."""
    import importlib
    mod_path, cls_name = MODELS[name].rsplit(".", 1)
    module = importlib.import_module(mod_path)
    cls = getattr(module, cls_name)
    return cls()


if __name__ == "__main__":
    main()
