"""Tests for benchmarking utilities."""

import csv

import pytest

from queens_ga.benchmark import (
    BenchmarkSummary,
    export_results_to_csv,
    run_benchmark,
)
from queens_ga.config import GAConfig


def test_run_benchmark_returns_summary() -> None:
    """Verify benchmark statistics are calculated correctly."""

    config = GAConfig(
        board_size=8,
        seed=42,
    )

    summary = run_benchmark(config, runs=5)

    assert isinstance(summary, BenchmarkSummary)
    assert summary.total_runs == 5
    assert 0 <= summary.successful_runs <= 5
    assert 0.0 <= summary.success_rate <= 100.0
    assert summary.average_generations >= 0
    assert summary.average_runtime_seconds > 0
    assert len(summary.results) == 5


def test_benchmark_results_have_valid_values() -> None:
    """Verify individual benchmark results contain valid values."""

    config = GAConfig(seed=42)

    summary = run_benchmark(config, runs=3)

    for index, result in enumerate(summary.results, start=1):
        assert result.run_number == index
        assert isinstance(result.success, bool)
        assert 0 <= result.generations <= config.max_generations
        assert result.runtime_seconds > 0


def test_benchmark_is_reproducible() -> None:
    """Verify benchmark outcomes are reproducible with a fixed seed."""

    config = GAConfig(seed=42)

    first = run_benchmark(config, runs=3)
    second = run_benchmark(config, runs=3)

    first_outcomes = [
        (result.success, result.generations)
        for result in first.results
    ]

    second_outcomes = [
        (result.success, result.generations)
        for result in second.results
    ]

    assert first_outcomes == second_outcomes


def test_benchmark_rejects_invalid_run_count() -> None:
    """Verify benchmark rejects run counts smaller than one."""

    config = GAConfig()

    with pytest.raises(ValueError):
        run_benchmark(config, runs=0)

    with pytest.raises(ValueError):
        run_benchmark(config, runs=-1)


def test_export_results_to_csv(tmp_path) -> None:
    """Verify benchmark results are exported correctly to CSV."""

    config = GAConfig(seed=42)
    summary = run_benchmark(config, runs=3)

    output_path = tmp_path / "results" / "benchmark.csv"

    export_results_to_csv(summary, output_path)

    assert output_path.exists()

    with output_path.open(
        "r",
        newline="",
    ) as csv_file:
        rows = list(csv.DictReader(csv_file))

    assert len(rows) == 3
    assert list(rows[0].keys()) == [
        "run_number",
        "success",
        "generations",
        "runtime_seconds",
    ]


def test_export_creates_parent_directories(tmp_path) -> None:
    """Verify CSV export creates missing parent directories."""

    config = GAConfig(seed=42)
    summary = run_benchmark(config, runs=1)

    output_path = tmp_path / "nested" / "folder" / "results.csv"

    export_results_to_csv(summary, output_path)

    assert output_path.exists()
