"""Tests for the genetic algorithm solver."""

from queens_ga.config import GAConfig
from queens_ga.engine import fitness
from queens_ga.solver import genetic_algorithm


def test_genetic_algorithm_finds_valid_solution() -> None:
    """Verify the solver finds a valid eight-queens solution."""

    config = GAConfig(seed=42)

    solution, generations = genetic_algorithm(config)

    assert solution is not None
    assert len(solution) == config.board_size
    assert sorted(solution) == list(range(config.board_size))
    assert fitness(solution) == (
        config.board_size * (config.board_size - 1) // 2
    )
    assert 0 <= generations <= config.max_generations


def test_genetic_algorithm_is_reproducible() -> None:
    """Verify identical seeds produce identical results."""

    config = GAConfig(seed=42)

    first_result = genetic_algorithm(config)
    second_result = genetic_algorithm(config)

    assert first_result == second_result


def test_genetic_algorithm_handles_single_queen() -> None:
    """Verify the solver handles a one-queen board."""

    config = GAConfig(board_size=1, seed=42)

    solution, generations = genetic_algorithm(config)

    assert solution == [0]
    assert generations == 0


def test_genetic_algorithm_respects_generation_limit() -> None:
    """Verify the solver never exceeds its generation limit."""

    config = GAConfig(
        board_size=8,
        max_generations=1,
        seed=42,
    )

    solution, generations = genetic_algorithm(config)

    assert solution is not None
    assert generations <= config.max_generations
