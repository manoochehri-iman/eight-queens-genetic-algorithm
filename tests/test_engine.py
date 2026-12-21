"""Tests for genetic algorithm engine operations."""

import random

import pytest

from queens_ga.config import GAConfig
from queens_ga.engine import (
    count_conflicts,
    create_chromosome,
    create_population,
    crossover,
    fitness,
    mutate,
    tournament_selection,
)


def test_create_chromosome() -> None:
    """Verify chromosome contains every column exactly once."""

    config = GAConfig(seed=42)
    rng = random.Random(42)

    chromosome = create_chromosome(config, rng)

    assert len(chromosome) == config.board_size
    assert sorted(chromosome) == list(range(config.board_size))


def test_create_population() -> None:
    """Verify population has the configured size."""

    config = GAConfig(population_size=50, seed=42)
    rng = random.Random(42)

    population = create_population(config, rng)

    assert len(population) == 50

    for chromosome in population:
        assert len(chromosome) == config.board_size
        assert sorted(chromosome) == list(range(config.board_size))


@pytest.mark.parametrize(
    ("chromosome", "expected"),
    [
        ([0, 1, 2, 3], 6),
        ([0, 2, 1, 3], 2),
        ([1, 3, 0, 2], 0),
        ([0], 0),
    ],
)
def test_count_conflicts(
    chromosome: list[int],
    expected: int,
) -> None:
    """Verify diagonal conflict counting."""

    assert count_conflicts(chromosome) == expected


def test_fitness() -> None:
    """Verify fitness scores for valid chromosomes."""

    assert fitness([1, 3, 0, 2]) == 6
    assert fitness([0, 1, 2, 3]) == 0


def test_tournament_selection() -> None:
    """Verify tournament selection returns a population member."""

    config = GAConfig(seed=42)
    rng = random.Random(42)
    population = create_population(config, rng)

    selected = tournament_selection(population, config, rng)

    assert selected in population
    assert len(selected) == config.board_size
    assert sorted(selected) == list(range(config.board_size))


def test_crossover() -> None:
    """Verify crossover produces valid offspring."""

    config = GAConfig(crossover_rate=1.0, seed=42)
    rng = random.Random(42)

    parent_one = [0, 1, 2, 3, 4, 5, 6, 7]
    parent_two = [7, 6, 5, 4, 3, 2, 1, 0]

    child_one, child_two = crossover(
        parent_one,
        parent_two,
        config,
        rng,
    )

    for child in (child_one, child_two):
        assert len(child) == config.board_size
        assert sorted(child) == list(range(config.board_size))


def test_crossover_without_operation() -> None:
    """Verify crossover returns copies when crossover is disabled."""

    config = GAConfig(crossover_rate=0.0, seed=42)
    rng = random.Random(42)

    parent_one = [0, 1, 2, 3, 4, 5, 6, 7]
    parent_two = [7, 6, 5, 4, 3, 2, 1, 0]

    child_one, child_two = crossover(
        parent_one,
        parent_two,
        config,
        rng,
    )

    assert child_one == parent_one
    assert child_two == parent_two
    assert child_one is not parent_one
    assert child_two is not parent_two


def test_crossover_single_position() -> None:
    """Verify crossover handles a single-position chromosome."""

    config = GAConfig(
        board_size=1,
        population_size=2,
        elite_count=1,
        tournament_size=2,
    )
    rng = random.Random(42)

    parent_one = [0]
    parent_two = [0]

    child_one, child_two = crossover(
        parent_one,
        parent_two,
        config,
        rng,
    )

    assert child_one == parent_one
    assert child_two == parent_two
    assert child_one is not parent_one
    assert child_two is not parent_two


def test_mutation_preserves_valid_chromosome() -> None:
    """Verify mutation preserves chromosome validity."""

    config = GAConfig(mutation_rate=1.0, seed=42)
    rng = random.Random(42)

    chromosome = [0, 1, 2, 3, 4, 5, 6, 7]

    mutated = mutate(chromosome, config, rng)

    assert len(mutated) == config.board_size
    assert sorted(mutated) == list(range(config.board_size))
    assert mutated != chromosome


def test_mutation_without_operation() -> None:
    """Verify mutation returns an unchanged copy when disabled."""

    config = GAConfig(mutation_rate=0.0, seed=42)
    rng = random.Random(42)

    chromosome = [0, 1, 2, 3, 4, 5, 6, 7]

    mutated = mutate(chromosome, config, rng)

    assert mutated == chromosome
    assert mutated is not chromosome


def test_mutation_single_position() -> None:
    """Verify mutation handles a single-position chromosome."""

    config = GAConfig(
        board_size=1,
        population_size=2,
        elite_count=1,
        tournament_size=2,
    )
    rng = random.Random(42)

    chromosome = [0]

    mutated = mutate(chromosome, config, rng)

    assert mutated == chromosome
    assert mutated is not chromosome
