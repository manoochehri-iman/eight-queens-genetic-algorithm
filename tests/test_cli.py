"""Tests for the command-line interface."""

import csv

import pytest

from queens_ga.__main__ import create_parser, main
from queens_ga.config import GAConfig


def test_argument_parser_defaults() -> None:
    """Verify default command-line arguments."""

    parser = create_parser()
    args = parser.parse_args([])

    assert args.size == 8
    assert args.population == 100
    assert args.mutation_rate == 0.2
    assert args.crossover_rate == 0.9
    assert args.max_generations == 1000
    assert args.seed is None
    assert args.solutions == 1
    assert args.max_attempts is None
    assert args.benchmark_runs is None
    assert args.csv_output is None


def test_argument_parser_custom_values() -> None:
    """Verify custom command-line arguments."""

    parser = create_parser()
    args = parser.parse_args(
        [
            "--size", "4",
            "--population", "50",
            "--mutation-rate", "0.1",
            "--crossover-rate", "0.8",
            "--max-generations", "500",
            "--seed", "42",
            "--solutions", "3",
            "--max-attempts", "60",
            "--benchmark-runs", "10",
            "--csv-output", "results.csv",
        ]
    )

    assert args.size == 4
    assert args.population == 50
    assert args.mutation_rate == 0.1
    assert args.crossover_rate == 0.8
    assert args.max_generations == 500
    assert args.seed == 42
    assert args.solutions == 3
    assert args.max_attempts == 60
    assert args.benchmark_runs == 10
    assert args.csv_output == "results.csv"


def test_argument_parser_rejects_invalid_size() -> None:
    """Verify invalid board sizes are rejected by configuration."""

    parser = create_parser()
    args = parser.parse_args(["--size", "3"])

    with pytest.raises(ValueError):
        GAConfig(board_size=args.size)


def test_main_runs_successfully(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the main function displays a valid solution."""

    monkeypatch.setattr("sys.argv", ["queens_ga", "--seed", "42"])

    main()

    output = capsys.readouterr().out

    assert "N-Queens Genetic Algorithm" in output
    assert "Status: Solution found." in output
    assert "Fitness: 28/28" in output
    assert "Total solutions found: 1" in output


def test_main_finds_multiple_solutions(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the CLI can display multiple distinct solutions."""

    monkeypatch.setattr(
        "sys.argv",
        ["queens_ga", "--solutions", "3", "--seed", "42"],
    )

    main()

    output = capsys.readouterr().out

    assert "Requested solutions: 3" in output
    assert "Solution 1" in output
    assert "Solution 2" in output
    assert "Solution 3" in output
    assert "Total solutions found: 3" in output


def test_main_reports_no_single_solution(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the CLI handles an unsuccessful single search."""

    monkeypatch.setattr("sys.argv", ["queens_ga"])
    monkeypatch.setattr(
        "queens_ga.__main__.genetic_algorithm",
        lambda config: (None, config.max_generations),
    )

    main()

    output = capsys.readouterr().out

    assert "No solution was found." in output
    assert "N-Queens Genetic Algorithm" not in output


def test_main_reports_no_multiple_solutions(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the CLI handles an unsuccessful multiple search."""

    monkeypatch.setattr(
        "sys.argv",
        ["queens_ga", "--solutions", "2"],
    )
    monkeypatch.setattr(
        "queens_ga.__main__.find_multiple_solutions",
        lambda config, solution_count, max_attempts: [],
    )

    main()

    output = capsys.readouterr().out

    assert "Requested solutions: 2" in output
    assert "No solution was found." in output


def test_main_reports_incomplete_solution(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the CLI reports a solution with incomplete fitness."""

    monkeypatch.setattr("sys.argv", ["queens_ga", "--size", "4"])
    monkeypatch.setattr(
        "queens_ga.__main__.genetic_algorithm",
        lambda config: ([0, 1, 2, 3], 10),
    )

    main()

    output = capsys.readouterr().out

    assert "Status: No complete solution found." in output


def test_main_reports_fewer_solutions_than_requested(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the CLI reports when fewer solutions are found."""

    monkeypatch.setattr(
        "sys.argv",
        ["queens_ga", "--solutions", "3", "--max-attempts", "5"],
    )
    monkeypatch.setattr(
        "queens_ga.__main__.find_multiple_solutions",
        lambda config, solution_count, max_attempts: [
            ([1, 3, 0, 2], 5)
        ],
    )

    main()

    output = capsys.readouterr().out

    assert "Maximum attempts: 5" in output
    assert "Total solutions found: 1" in output
    assert "The requested number of distinct solutions" in output


def test_main_uses_default_max_attempts_display(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Verify the default attempt limit is displayed."""

    monkeypatch.setattr(
        "sys.argv",
        ["queens_ga", "--solutions", "2"],
    )
    monkeypatch.setattr(
        "queens_ga.__main__.find_multiple_solutions",
        lambda config, solution_count, max_attempts: [
            ([1, 3, 0, 2], 5)
        ],
    )

    main()

    output = capsys.readouterr().out

    assert "Maximum attempts: 40" in output


def test_main_runs_benchmark_and_exports_csv(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path,
) -> None:
    """Verify benchmark mode displays statistics and exports CSV."""

    output_path = tmp_path / "benchmark.csv"

    monkeypatch.setattr(
        "sys.argv",
        [
            "queens_ga",
            "--benchmark-runs", "3",
            "--seed", "42",
            "--csv-output", str(output_path),
        ],
    )

    main()

    output = capsys.readouterr().out

    assert "Benchmark Results" in output
    assert "Total runs: 3" in output
    assert "Successful runs:" in output
    assert "Success rate:" in output
    assert "Average generations:" in output
    assert "Average runtime:" in output
    assert output_path.exists()

    with output_path.open("r", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(rows) == 3


def test_main_uses_default_csv_path(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path,
) -> None:
    """Verify benchmark mode uses the default CSV filename."""

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "sys.argv",
        ["queens_ga", "--benchmark-runs", "2"],
    )

    main()

    output = capsys.readouterr().out

    assert "CSV file: benchmark_results.csv" in output
    assert (tmp_path / "benchmark_results.csv").exists()


@pytest.mark.parametrize(
    "arguments",
    [
        ["--solutions", "0"],
        ["--solutions", "-1"],
        ["--max-attempts", "0"],
        ["--max-attempts", "-1"],
    ],
)
def test_main_rejects_invalid_search_arguments(
    monkeypatch: pytest.MonkeyPatch,
    arguments: list[str],
) -> None:
    """Verify invalid solution search arguments are rejected."""

    monkeypatch.setattr("sys.argv", ["queens_ga", *arguments])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2


@pytest.mark.parametrize(
    "arguments",
    [
        ["--benchmark-runs", "0"],
        ["--benchmark-runs", "-1"],
        ["--csv-output", "results.csv"],
        ["--benchmark-runs", "5", "--solutions", "2"],
        ["--benchmark-runs", "5", "--max-attempts", "10"],
    ],
)
def test_main_rejects_invalid_benchmark_arguments(
    monkeypatch: pytest.MonkeyPatch,
    arguments: list[str],
) -> None:
    """Verify invalid benchmark argument combinations are rejected."""

    monkeypatch.setattr("sys.argv", ["queens_ga", *arguments])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2


def test_main_rejects_invalid_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify the main function rejects invalid configuration."""

    monkeypatch.setattr("sys.argv", ["queens_ga", "--size", "3"])

    with pytest.raises(SystemExit) as error:
        main()

    assert error.value.code == 2
