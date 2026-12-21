# Eight Queens Genetic Algorithm

A modular, configurable, and reproducible Python implementation of the N-Queens problem using a Genetic Algorithm (GA).

The project focuses on clean architecture, maintainability, automated testing, and extensibility.

## Author

**Iman**

## Features

- Configurable chessboard size and genetic algorithm parameters.
- Reproducible execution using random seeds.
- Tournament selection.
- Order crossover.
- Swap mutation.
- Elitism.
- Search for multiple distinct solutions.
- Benchmarking across multiple independent runs.
- CSV export of benchmark results.
- Command-line interface (CLI).
- Input validation and automated tests.
- Modular source code with type hints and documentation.

## Requirements

- Python 3.10 or higher.
- pip
- No external runtime dependencies.

## Installation

Clone the repository:

```bash
git clone https://github.com/manoochehri-iman/eight-queens-genetic-algorithm.git
cd eight-queens-genetic-algorithm
```

Install the project with development dependencies:

```bash
python -m pip install -e ".[dev]"
```

## Usage

### Run with default settings

```bash
python -m queens_ga
```

### Configure the board size

```bash
python -m queens_ga --size 12
```

### Configure genetic algorithm parameters

```bash
python -m queens_ga --size 8 --population 150 --mutation-rate 0.15 --crossover-rate 0.9 --max-generations 1000
```

### Reproducible execution

```bash
python -m queens_ga --seed 42
```

### Find multiple distinct solutions

```bash
python -m queens_ga --solutions 5 --seed 42
```

Set the maximum number of independent attempts:

```bash
python -m queens_ga --solutions 5 --max-attempts 100 --seed 42
```

Multiple-solution search uses independent algorithm runs and is best-effort. It does not guarantee exhaustive enumeration of all possible solutions.

### Run benchmarks

Execute 100 independent runs:

```bash
python -m queens_ga --benchmark-runs 100 --seed 42
```

Export individual run results to CSV:

```bash
python -m queens_ga --benchmark-runs 100 --seed 42 --csv-output results.csv
```

Benchmark statistics include:

- Total runs
- Successful runs
- Success rate
- Average generations
- Average runtime

The CSV file contains individual run results.

### Command-line help

```bash
python -m queens_ga --help
```

## Command-Line Options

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

## Repository analysis (VANTEX)

VANTEX inspects a local repository and summarizes its structure, test files, documentation and detected languages. Only phases 1 and 2 of the planned roadmap are implemented; there is no unified entry point yet. See [docs/VANTEX.md](docs/VANTEX.md) for the current API, examples and known limitations.

Run the VANTEX tests with:

```bash
python -m pytest tests/test_vantex -q
```

## Project Structure

```text
eight-queens-genetic-algorithm/
├── src/
│   ├── queens_ga/
│   │   ├── __init__.py
│   │   ├── __main__.py
│   │   ├── benchmark.py
│   │   ├── config.py
│   │   ├── engine.py
│   │   └── solver.py
│   ├── project_updates/
│   └── vantex/
├── tests/
│   ├── test_benchmark.py
│   ├── test_cli.py
│   ├── test_config.py
│   ├── test_engine.py
│   ├── test_multiple_solutions.py
│   ├── test_solver.py
│   ├── test_project_updates/
│   └── test_vantex/
├── docs/
│   └── VANTEX.md
├── .github/
│   └── workflows/
├── queens_ga_legacy.py
├── pyproject.toml
├── .gitignore
├── LICENSE
└── README.md
```

## Algorithm Overview

The implementation represents each candidate solution as a permutation of queen positions.

This representation ensures that no two queens share the same row or column. The fitness function evaluates the number of diagonal conflicts.

The genetic algorithm follows these steps:

1. Random population initialization.
2. Fitness evaluation.
3. Tournament selection.
4. Order crossover.
5. Swap mutation.
6. Elitism to preserve strong candidates.
7. Termination when a valid solution is found or the generation limit is reached.

## Testing

The project uses pytest for automated testing.

Run the complete test suite:

```bash
pytest
```

Run tests with verbose output:

```bash
pytest -v
```

## Benchmarking Notes

Benchmark results depend on board size, algorithm configuration, random seed, and execution environment.

A successful run indicates that a valid solution was found within the configured generation limit. Runtime measurements may vary between executions and systems.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.