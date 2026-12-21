"""Benchmarking utilities for the N-Queens genetic algorithm."""

import csv
import time
from dataclasses import dataclass, replace
from pathlib import Path

from queens_ga.config import GAConfig
from queens_ga.engine import fitness
from queens_ga.solver import genetic_algorithm


@dataclass(frozen=True)
class BenchmarkResult:
    """Store the result of a single benchmark run."""

    run_number: int
    success: bool
    generations: int
    runtime_seconds: float


@dataclass(frozen=True)
class BenchmarkSummary:
    """Store aggregated benchmark statistics."""

    total_runs: int
    successful_runs: int
    success_rate: float
    average_generations: float
    average_runtime_seconds: float
    results: tuple[BenchmarkResult, ...]


def run_benchmark(
    config: GAConfig,
    runs: int,
) -> BenchmarkSummary:
    """Execute multiple independent runs and summarize their results."""

    if runs < 1:
        raise ValueError("Number of benchmark runs must be at least 1.")

    results: list[BenchmarkResult] = []

    max_fitness = config.board_size * (
        config.board_size - 1
    ) // 2

    for run_number in range(1, runs + 1):
        run_seed = (
            config.seed + run_number - 1
            if config.seed is not None
            else None
        )

        run_config = replace(config, seed=run_seed)

        start_time = time.perf_counter()
        solution, generations = genetic_algorithm(run_config)
        runtime_seconds = time.perf_counter() - start_time

        success = (
            solution is not None
            and fitness(solution) == max_fitness
        )

        results.append(
            BenchmarkResult(
                run_number=run_number,
                success=success,
                generations=generations,
                runtime_seconds=runtime_seconds,
            )
        )

    successful_runs = sum(
        result.success
        for result in results
    )

    average_generations = sum(
        result.generations
        for result in results
    ) / runs

    average_runtime_seconds = sum(
        result.runtime_seconds
        for result in results
    ) / runs

    return BenchmarkSummary(
        total_runs=runs,
        successful_runs=successful_runs,
        success_rate=successful_runs / runs * 100,
        average_generations=average_generations,
        average_runtime_seconds=average_runtime_seconds,
        results=tuple(results),
    )


def export_results_to_csv(
    summary: BenchmarkSummary,
    output_path: str | Path,
) -> None:
    """Export individual benchmark results to a CSV file."""

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        newline="",
    ) as csv_file:
        writer = csv.writer(csv_file)

        writer.writerow(
            [
                "run_number",
                "success",
                "generations",
                "runtime_seconds",
            ]
        )

        for result in summary.results:
            writer.writerow(
                [
                    result.run_number,
                    result.success,
                    result.generations,
                    f"{result.runtime_seconds:.8f}",
                ]
            )