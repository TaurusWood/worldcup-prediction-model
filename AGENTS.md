# Repository Guidelines

## Project Structure & Module Organization

This repository is a Python-oriented project for the WCPM-v1 World Cup match prediction model. The current codebase is a documented skeleton:

- `docs/specs/` contains the authoritative model and dataset specifications.
- `docs/decisions/decision-log.md` records confirmed decisions, rejected ideas, assumptions, and next steps.
- `src/` is reserved for implementation modules: data loading, feature engineering, models, evaluation, and utilities.
- `tests/` mirrors the planned `src/` layout with data, model, evaluation, and utility tests.
- `data/raw/` stores immutable source data; `data/processed/` stores derived datasets.
- `models/` stores generated model artifacts and metadata.
- `notebooks/` is for exploratory analysis and experiment notes.

## Build, Test, and Development Commands

No package manager file or formal CLI exists yet. Until `pyproject.toml`, `requirements.txt`, or a `Makefile` is added, use direct Python tooling:

```bash
python -m pytest tests
python -m compileall src
jupyter lab notebooks
```

When adding the first implementation, also add reproducible setup and test commands to `README.md` and this file.

## Coding Style & Naming Conventions

Use Python 3 conventions with 4-space indentation, type hints for public functions, and clear module boundaries. Prefer readable, explicit names over compact abbreviations. Keep dataset fields aligned with `docs/specs/dataset-spec-v1.md`, for example `elo_diff`, `market_implied_a`, and `injury_score_b`. Model artifact names should follow `models/README.md`, such as `wcpm_v1_full_20260101.pkl`.

## Testing Guidelines

Use `pytest` for automated tests. Place tests under `tests/test_data/`, `tests/test_models/`, `tests/test_evaluation/`, and `tests/test_utils/` as implementation appears. Name files `test_<module>.py` and tests `test_<behavior>()`. Prioritize tests for probability calculations, no-data-leakage checks, evaluation metrics, and ablation toggles.

## Commit & Pull Request Guidelines

The current history uses Conventional Commit style, for example `feat: 初始化 WCPM-v1 项目文档和骨架`. Continue using short prefixes such as `feat:`, `fix:`, `docs:`, `test:`, and `refactor:`.

Pull requests should include a concise summary, affected docs or modules, test results, and any decision-log updates. For model or data changes, document sources, generation steps, leakage controls, and reproducibility assumptions.

## Agent-Specific Instructions

Do not commit raw datasets, processed datasets, trained model files, secrets, or notebook checkpoints. Important modeling decisions must be synchronized to `docs/decisions/decision-log.md`. Keep changes incremental: validate baselines before expanding feature layers.
