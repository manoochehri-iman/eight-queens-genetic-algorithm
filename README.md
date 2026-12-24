# Eight Queens Genetic Algorithm

> **VANTEX has moved:** VANTEX is now an independent product at [manoochehri-iman/vantex](https://github.com/manoochehri-iman/vantex). This repository is kept as a historical archive; see [docs/VANTEX.md](docs/VANTEX.md) for its original status and limitations.

This repository contains three separate Python packages developed in one codebase: `queens_ga`, `project_updates`, and `vantex`. They are packaged together for now, but VANTEX does not import or depend on the other two.

| Package | What it does | Entry point |
|---|---|---|
| `queens_ga` | N-Queens solver using a genetic algorithm, with benchmarking and CSV export | `python -m queens_ga` or `queens-ga` |
| `project_updates` | Summarises Git history into activity reports | Python API: `ProjectUpdatePipeline` |
| `vantex` | Repository analysis reports (discovery, metadata, languages, Python imports/structure signals, 4 levels, Markdown/JSON) | `python -m vantex analyze <path>` (or `vantex ...` after install) |

VANTEX status and limitations live in one place: the capability table and "Known limitations" section in [docs/VANTEX.md](docs/VANTEX.md).

**Author:** Iman

## Installation

Requirements: Python 3.10 or higher and pip. No external runtime dependencies.

User install (from the repository root):

```bash
python -m pip install .
```

Development install (editable, with tests):

```bash
git clone https://github.com/manoochehri-iman/eight-queens-genetic-algorithm.git
cd eight-queens-genetic-algorithm
python -m pip install -e ".[dev]"
```

> Note: the `vantex` and `queens-ga` console commands are declared in `pyproject.toml`. If a command is not found in an existing editable environment, use `python -m vantex ...` / `python -m queens_ga ...` or reinstall the package (`python -m pip install -e .`).

## queens_ga

### Features

- Configurable chessboard size and genetic algorithm parameters.
- Reproducible execution using random seeds.
- Tournament selection, order crossover, swap mutation and elitism.
- Search for multiple distinct solutions (best-effort, not exhaustive).
- Benchmarking across multiple independent runs, with optional CSV export.
- Command-line interface and automated tests.

### Usage

```bash
python -m queens_ga
python -m queens_ga --size 12
python -m queens_ga --seed 42
python -m queens_ga --solutions 5 --seed 42
python -m queens_ga --solutions 5 --max-attempts 100 --seed 42
python -m queens_ga --benchmark-runs 100 --seed 42
python -m queens_ga --benchmark-runs 100 --seed 42 --csv-output results.csv
python -m queens_ga --help
```

### Command-line options

| Option | Description |
|---|---|
| `--size` | Chessboard size |
| `--population` | Population size |
| `--mutation-rate` | Mutation probability |
| `--crossover-rate` | Crossover probability |
| `--max-generations` | Maximum generation index |
| `--seed` | Random seed |
| `--solutions` | Number of distinct solutions requested |
| `--max-attempts` | Maximum independent attempts |
| `--benchmark-runs` | Number of benchmark runs |
| `--csv-output` | CSV output path |

### Algorithm overview

Each candidate solution is a permutation of queen positions, so no two queens share a row or column. The fitness function counts diagonal conflicts. Each generation evaluates fitness, applies tournament selection, order crossover and swap mutation, and keeps strong candidates through elitism. It stops when a valid solution is found or the generation limit is reached.

Benchmark results depend on board size, configuration, random seed and execution environment. Runtime measurements vary between systems; a successful run only means a valid solution was found within the configured limit.

## project_updates

`project_updates` turns Git history into an aggregate activity report. It classifies commits, scores them and reports changed areas and file counts. Scores measure **activity**, not code quality.

```python
from project_updates.pipeline import ProjectUpdatePipeline

report = ProjectUpdatePipeline(".").run_from_history(limit=5)
print(report.total_commits, report.total_files_changed)
```

Current limitations: merge commits are excluded by default, renames are not detected (`--no-renames`), and only added, modified and deleted file statuses are counted. Binary files contribute zero line changes. There is no CLI entry point yet.

## VANTEX

VANTEX reads a local directory and summarises its files, structural metadata, documentation, test files and detected languages. Reports have four detail levels: `simple` for non-technical users, `standard` (default) for junior users, `medium` for a practical report plus an import summary, and `advanced` for senior users with the full Python import list, import cycles and branching-complexity hotspots. Import analysis, import cycles and branching complexity are **Python-only** (`.py` files parsed with `ast`); language detection covers the curated registry of code and data/docs languages. The Python API exposes the same data as dataclasses.

```bash
python -m vantex analyze .
python -m vantex analyze . --level simple
python -m vantex analyze . --level medium
python -m vantex analyze . --level advanced
python -m vantex analyze . --format json
python -m vantex analyze . --output report.md
```

After `python -m pip install .`, the same commands are also available as `vantex ...`.

```python
from pathlib import Path

from vantex.languages.detector import LanguageDetector
from vantex.repository.discovery import RepositoryDiscovery
from vantex.repository.metadata import RepositoryMetadataAnalyzer

snapshot = RepositoryDiscovery().discover(Path("."))
metadata = RepositoryMetadataAnalyzer().analyze(snapshot)
report = LanguageDetector().detect(snapshot)

print("Files:", snapshot.file_count)
print("Test files:", [file.path for file in metadata.test_files])
print("Languages:", [(item.language, item.file_count) for item in report.languages])
print("Data & docs:", [(item.language, item.file_count) for item in report.data_and_docs])
```

See [docs/VANTEX.md](docs/VANTEX.md) for the full API, a runnable example, known limitations and the roadmap, [docs/LANGUAGES.md](docs/LANGUAGES.md) for the full language registry table, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the current architecture and support-level model.

## Testing

Run all tests for the three packages:

```bash
python -m pytest
```

Run only the VANTEX tests:

```bash
python -m pytest tests/test_vantex -q
```

## Repository structure

```text
src/
├── queens_ga/
├── project_updates/
└── vantex/
tests/
docs/
└── VANTEX.md
pyproject.toml
LICENSE
README.md
```

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
