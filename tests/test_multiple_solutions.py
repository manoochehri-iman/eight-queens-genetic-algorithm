"""Tests for finding multiple unique N-Queens solutions."""

import pytest

from queens_ga.config import GAConfig
from queens_ga.engine import fitness
from queens_ga.solver import find_multiple_solutions


def test_finds_multiple_unique_solutions() -> None:
    """Verify multiple distinct valid solutions can be found."""

    config = GAConfig(
        board_size=8,
        population_size=100,
        seed=42,
    )

    solutions = find_multiple_solutions(
        config,
        solution_count=5,
        max_attempts=100,
    )

    assert 1 <= len(solutions) <= 5

    solution_keys = [
        tuple(solution)
        for solution, _ in solutions
    ]

    assert len(solution_keys) == len(set(solution_keys))

    for solution, generations in solutions:
        assert len(solution) == config.board_size
        assert sorted(solution) == list(range(config.board_size))
        assert fitness(solution) == 28
        assert 0 <= generations <= config.max_generations


def test_respects_requested_solution_count() -> None:
    """Verify the requested number of solutions is respected."""

    config = GAConfig(
        board_size=4,
        population_size=50,
        seed=42,
    )

    solutions = find_multiple_solutions(
        config,
        solution_count=2,
        max_attempts=100,
    )

    assert len(solutions) <= 2


def test_returns_no_more_than_available_attempts() -> None:
    """Verify the maximum number of attempts is respected."""

    config = GAConfig(
        board_size=8,
        seed=42,
    )

    solutions = find_multiple_solutions(
        config,
        solution_count=10,
        max_attempts=1,
    )

    assert len(solutions) <= 1


@pytest.mark.parametrize("solution_count", [0, -1, -5])
def test_rejects_invalid_solution_count(
    solution_count: int,
) -> None:
    """Reject solution counts smaller than one."""

    config = GAConfig()

    with pytest.raises(ValueError):
        find_multiple_solutions(
            config,
            solution_count=solution_count,
        )


@pytest.mark.parametrize("max_attempts", [0, -1, -5])
def test_rejects_invalid_max_attempts(
    max_attempts: int,
) -> None:
    """Reject maximum attempt counts smaller than one."""

    config = GAConfig()

    with pytest.raises(ValueError):
        find_multiple_solutions(
            config,
            solution_count=2,
            max_attempts=max_attempts,
        )


def test_reproducibility() -> None:
    """Verify identical seeds produce identical solution lists."""

    config = GAConfig(
        board_size=8,
        seed=42,
    )

    first_result = find_multiple_solutions(
        config,
        solution_count=3,
        max_attempts=60,
    )

    second_result = find_multiple_solutions(
        config,
        solution_count=3,
        max_attempts=60,
    )

    assert first_result == second_result


def test_skips_attempts_without_valid_solution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify attempts without a valid solution are skipped."""

    config = GAConfig(board_size=4, seed=42)

    monkeypatch.setattr(
        "queens_ga.solver.genetic_algorithm",
        lambda _: (None, 0),
    )

    solutions = find_multiple_solutions(
        config,
        solution_count=1,
        max_attempts=2,
    )

    assert solutions == []


def test_skips_duplicate_solutions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify duplicate solutions are not added twice."""

    config = GAConfig(board_size=4, seed=42)
    solution = [1, 3, 0, 2]

    attempts = iter([
        (solution, 5),
        (solution.copy(), 6),
    ])

    monkeypatch.setattr(
        "queens_ga.solver.genetic_algorithm",
        lambda _: next(attempts),
    )

    solutions = find_multiple_solutions(
        config,
        solution_count=2,
        max_attempts=2,
    )

    assert solutions == [(solution, 5)]
