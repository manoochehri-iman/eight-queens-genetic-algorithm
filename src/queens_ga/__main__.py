"""Command-line interface for the N-Queens genetic algorithm."""

import argparse

from queens_ga.benchmark import export_results_to_csv, run_benchmark
from queens_ga.config import GAConfig
from queens_ga.engine import fitness
from queens_ga.solver import find_multiple_solutions, genetic_algorithm


def create_parser() -> argparse.ArgumentParser:
    """Create and configure the command-line argument parser."""

    defaults = GAConfig()

    parser = argparse.ArgumentParser(
        description="Solve the N-Queens problem using a genetic algorithm."
    )

    parser.add_argument(
        "--size",
        type=int,
        default=defaults.board_size,
        help="Board size (default: 8).",
    )
    parser.add_argument(
        "--population",
        type=int,
        default=defaults.population_size,
        help="Population size (default: 100).",
    )
    parser.add_argument(
        "--mutation-rate",
        type=float,
        default=defaults.mutation_rate,
        help="Mutation probability (default: 0.2).",
    )
    parser.add_argument(
        "--crossover-rate",
        type=float,
        default=defaults.crossover_rate,
        help="Crossover probability (default: 0.9).",
    )
    parser.add_argument(
        "--max-generations",
        type=int,
        default=defaults.max_generations,
        help="Maximum number of generations (default: 1000).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=defaults.seed,
        help="Random seed for reproducible execution.",
    )
    parser.add_argument(
        "--solutions",
        type=int,
        default=1,
        help="Number of distinct solutions to find (default: 1).",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=None,
        help="Maximum independent runs when searching for multiple solutions.",
    )
    parser.add_argument(
        "--benchmark-runs",
        type=int,
        default=None,
        help="Run benchmark mode with the specified number of runs.",
    )
    parser.add_argument(
        "--csv-output",
        type=str,
        default=None,
        help="CSV output path for benchmark results.",
    )

    return parser


def print_board(solution: list[int]) -> None:
    """Display a chessboard containing the queen positions."""

    board_size = len(solution)

    print("\nBoard:")

    for row in range(board_size):
        cells = [
            "Q" if solution[column] == row else "."
            for column in range(board_size)
        ]
        print(" ".join(cells))


def print_configuration(config: GAConfig) -> None:
    """Display the active genetic algorithm configuration."""

    print("N-Queens Genetic Algorithm")
    print("--------------------------")
    print(f"Board size: {config.board_size}")
    print(f"Population size: {config.population_size}")
    print(f"Mutation rate: {config.mutation_rate}")
    print(f"Crossover rate: {config.crossover_rate}")
    print(f"Maximum generations: {config.max_generations}")
    print(f"Random seed: {config.seed}")


def run_benchmark_mode(
    config: GAConfig,
    runs: int,
    csv_output: str | None,
) -> None:
    """Execute benchmark mode and export individual run results."""

    output_path = csv_output or "benchmark_results.csv"
    summary = run_benchmark(config, runs)

    print_configuration(config)
    print("\nBenchmark Results")
    print("--------------------------")
    print(f"Total runs: {summary.total_runs}")
    print(f"Successful runs: {summary.successful_runs}")
    print(f"Success rate: {summary.success_rate:.2f}%")
    print(f"Average generations: {summary.average_generations:.2f}")
    print(
        "Average runtime: "
        f"{summary.average_runtime_seconds:.8f} seconds"
    )

    export_results_to_csv(summary, output_path)
    print(f"CSV file: {output_path}")


def main() -> None:
    """Run the genetic algorithm using command-line arguments."""

    parser = create_parser()
    args = parser.parse_args()

    try:
        config = GAConfig(
            board_size=args.size,
            population_size=args.population,
            mutation_rate=args.mutation_rate,
            crossover_rate=args.crossover_rate,
            max_generations=args.max_generations,
            seed=args.seed,
        )

        if args.solutions < 1:
            raise ValueError("Solution count must be at least 1.")

        if args.max_attempts is not None and args.max_attempts < 1:
            raise ValueError("Maximum attempts must be at least 1.")

        if args.benchmark_runs is not None:
            if args.benchmark_runs < 1:
                raise ValueError("Benchmark runs must be at least 1.")

            if args.solutions != 1 or args.max_attempts is not None:
                raise ValueError(
                    "Benchmark mode cannot be combined with "
                    "--solutions or --max-attempts."
                )

        elif args.csv_output is not None:
            raise ValueError(
                "--csv-output requires --benchmark-runs."
            )

    except ValueError as error:
        parser.error(str(error))

    if args.benchmark_runs is not None:
        run_benchmark_mode(
            config,
            args.benchmark_runs,
            args.csv_output,
        )
        return

    if args.solutions == 1:
        solution, generations = genetic_algorithm(config)

        if solution is None:
            print("No solution was found.")
            return

        solutions = [(solution, generations)]
    else:
        solutions = find_multiple_solutions(
            config,
            solution_count=args.solutions,
            max_attempts=args.max_attempts,
        )

    print_configuration(config)
    print(f"Requested solutions: {args.solutions}")

    if args.solutions > 1:
        print(
            "Maximum attempts: "
            f"{args.max_attempts or args.solutions * 20}"
        )

    if not solutions:
        print("\nNo solution was found.")
        return

    max_fitness = config.board_size * (
        config.board_size - 1
    ) // 2

    for index, (solution, generations) in enumerate(solutions, start=1):
        current_fitness = fitness(solution)

        print(f"\nSolution {index}")
        print("--------------------------")
        print(f"Generations used: {generations}")
        print(f"Fitness: {current_fitness}/{max_fitness}")

        if current_fitness == max_fitness:
            print("Status: Solution found.")
        else:
            print("Status: No complete solution found.")

        print_board(solution)

    print(f"\nTotal solutions found: {len(solutions)}")

    if len(solutions) < args.solutions:
        print(
            "Note: The requested number of distinct solutions "
            "was not found within the attempt limit."
        )


if __name__ == "__main__":
    main()
