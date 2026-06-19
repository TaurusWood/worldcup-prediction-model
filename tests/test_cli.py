"""End-to-end CLI tests — verify python -m wcpm produces correct output."""

import csv
import subprocess
import sys
import tempfile
from pathlib import Path


SAMPLE_CSV = Path(__file__).parent.parent / "data" / "sample" / "sample_matches.csv"


def _run_cli(input_path, model=None) -> str:
    """Run the CLI with given args, return the output CSV path."""
    args = [sys.executable, "-m", "wcpm", str(input_path)]
    if model:
        args.extend(["--model", model])
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        out_path = f.name
    args.extend(["-o", out_path])
    result = subprocess.run(args, capture_output=True, text=True)
    assert result.returncode == 0, f"CLI failed: {result.stderr}"
    return out_path


def _read_csv(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ------------------------------------------------------------------
# elo-poisson (default)
# ------------------------------------------------------------------

def test_cli_default_model_produces_scores():
    """Default (elo-poisson) must populate top_score_1/2/3."""
    out = _run_cli(SAMPLE_CSV)  # no --model → default elo-poisson
    rows = _read_csv(out)
    assert len(rows) == 5
    for i, row in enumerate(rows):
        assert row["top_score_1"], f"Row {i}: top_score_1 is empty"
        assert row["top_score_2"], f"Row {i}: top_score_2 is empty"
        assert row["top_score_3"], f"Row {i}: top_score_3 is empty"
        # Verify format "X-Y"
        for col in ("top_score_1", "top_score_2", "top_score_3"):
            parts = row[col].split("-")
            assert len(parts) == 2, f"Row {i} {col}: expected 'X-Y', got {row[col]!r}"
            assert parts[0].isdigit() and parts[1].isdigit()


def test_cli_elo_poisson_explicit():
    """--model elo-poisson must also produce scores."""
    out = _run_cli(SAMPLE_CSV, model="elo-poisson")
    rows = _read_csv(out)
    assert len(rows) == 5
    for row in rows:
        assert row["top_score_1"]


def test_cli_elo_poisson_probabilities_sum_close_to_one():
    """All probability triples must sum to ~1."""
    out = _run_cli(SAMPLE_CSV, model="elo-poisson")
    rows = _read_csv(out)
    for row in rows:
        total = float(row["p_a_win"]) + float(row["p_draw"]) + float(row["p_b_win"])
        assert abs(total - 1.0) < 0.001, f"sum={total} for {row['match_id']}"


# ------------------------------------------------------------------
# odds (Baseline 0)
# ------------------------------------------------------------------

def test_cli_odds_model_no_scores():
    """--model odds must NOT produce scores (Baseline 0 limitation)."""
    out = _run_cli(SAMPLE_CSV, model="odds")
    rows = _read_csv(out)
    assert len(rows) == 5
    for row in rows:
        assert row["top_score_1"] == "", f"odds model should leave top_score_* empty"
        assert row["top_score_2"] == ""
        assert row["top_score_3"] == ""


def test_cli_odds_model_probabilities():
    """--model odds must still produce valid probabilities."""
    out = _run_cli(SAMPLE_CSV, model="odds")
    rows = _read_csv(out)
    for row in rows:
        total = float(row["p_a_win"]) + float(row["p_draw"]) + float(row["p_b_win"])
        assert abs(total - 1.0) < 0.001


# ------------------------------------------------------------------
# Error handling
# ------------------------------------------------------------------

def test_cli_invalid_model():
    """--model garbage must exit non-zero."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", str(SAMPLE_CSV), "--model", "garbage"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0


def test_cli_missing_input():
    """Missing input file must exit non-zero."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", "/nonexistent/file.csv"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0


# ------------------------------------------------------------------
# --evaluate mode
# ------------------------------------------------------------------

LABELED_CSV = SAMPLE_CSV.parent / "sample_labeled.csv"
WC2022_CSV = SAMPLE_CSV.parent / "worldcup_2022_group.csv"


def test_cli_evaluate_produces_comparison():
    """--evaluate must print a side-by-side metrics table."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", str(WC2022_CSV), "--evaluate"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, f"CLI --evaluate failed: {result.stderr}"
    output = result.stdout
    assert "odds" in output
    assert "elo-poisson" in output
    assert "brier" in output
    assert "accuracy" in output
    assert "upset_recall" in output
    assert "upset_precision" in output


def test_cli_evaluate_without_labels_fails():
    """--evaluate on a CSV without actual_result must exit non-zero."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", str(SAMPLE_CSV), "--evaluate"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "actual_result" in result.stderr


# ------------------------------------------------------------------
# --calibrate mode
# ------------------------------------------------------------------

def test_cli_calibrate_produces_sweep():
    """--calibrate must print alpha sweep table."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", str(WC2022_CSV), "--calibrate"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, f"CLI --calibrate failed: {result.stderr}"
    output = result.stdout
    assert "alpha" in output
    assert "brier" in output
    assert "pure odds" in output
    assert "pure elo" in output
    assert "★brier" in output


def test_cli_calibrate_without_labels_fails():
    """--calibrate on CSV without labels must exit non-zero."""
    result = subprocess.run(
        [sys.executable, "-m", "wcpm", str(SAMPLE_CSV), "--calibrate"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
