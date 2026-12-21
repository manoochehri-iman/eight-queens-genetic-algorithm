"""Tests for genetic algorithm configuration."""

import pytest

from queens_ga.config import GAConfig


def test_default_configuration() -> None:
    """Verify default configuration values."""

    config = GAConfig()

    assert config.board_size == 8
    assert config.population_size == 100
    assert config.mutation_rate == 0.2
    assert config.crossover_rate == 0.9
    assert config.max_generations == 1000
    assert config.elite_count == 2
    assert config.tournament_size == 3
    assert config.seed is None


@pytest.mark.parametrize("board_size", [1, 4, 8, 12])
def test_valid_board_sizes(board_size: int) -> None:
    """Accept supported board sizes."""

    config = GAConfig(board_size=board_size)

    assert config.board_size == board_size


@pytest.mark.parametrize("board_size", [0, 2, 3, -1])
def test_invalid_board_sizes(board_size: int) -> None:
    """Reject unsupported board sizes."""

    with pytest.raises(ValueError):
        GAConfig(board_size=board_size)


@pytest.mark.parametrize("population_size", [0, 1, -5])
def test_invalid_population_sizes(population_size: int) -> None:
    """Reject population sizes smaller than two."""

    with pytest.raises(ValueError):
        GAConfig(population_size=population_size)


@pytest.mark.parametrize("rate", [-0.1, 1.1, -1.0, 2.0])
def test_invalid_mutation_rates(rate: float) -> None:
    """Reject mutation rates outside the allowed range."""

    with pytest.raises(ValueError):
        GAConfig(mutation_rate=rate)


@pytest.mark.parametrize("rate", [-0.1, 1.1, -1.0, 2.0])
def test_invalid_crossover_rates(rate: float) -> None:
    """Reject crossover rates outside the allowed range."""

    with pytest.raises(ValueError):
        GAConfig(crossover_rate=rate)


@pytest.mark.parametrize("generations", [0, -1, -100])
def test_invalid_generation_limits(generations: int) -> None:
    """Reject generation limits smaller than one."""

    with pytest.raises(ValueError):
        GAConfig(max_generations=generations)


def test_invalid_elite_count() -> None:
    """Reject invalid elite counts."""

    with pytest.raises(ValueError):
        GAConfig(elite_count=-1)

    with pytest.raises(ValueError):
        GAConfig(population_size=10, elite_count=10)


def test_invalid_tournament_size() -> None:
    """Reject invalid tournament sizes."""

    with pytest.raises(ValueError):
        GAConfig(tournament_size=1)

    with pytest.raises(ValueError):
        GAConfig(population_size=5, tournament_size=6)


def test_configuration_is_immutable() -> None:
    """Verify configuration cannot be modified after creation."""

    config = GAConfig()

    with pytest.raises(AttributeError):
        config.board_size = 10
