"""Configuration settings for the N-Queens genetic algorithm."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GAConfig:
    """Store and validate genetic algorithm settings."""

    board_size: int = 8
    population_size: int = 100
    mutation_rate: float = 0.2
    crossover_rate: float = 0.9
    max_generations: int = 1000
    elite_count: int = 2
    tournament_size: int = 3
    seed: int | None = None

    def __post_init__(self) -> None:
        """Validate all configuration values."""

        if self.board_size < 1 or self.board_size in (2, 3):
            raise ValueError(
                "Board size must be 1 or at least 4."
            )

        if self.population_size < 2:
            raise ValueError(
                "Population size must be at least 2."
            )

        if not 0.0 <= self.mutation_rate <= 1.0:
            raise ValueError(
                "Mutation rate must be between 0 and 1."
            )

        if not 0.0 <= self.crossover_rate <= 1.0:
            raise ValueError(
                "Crossover rate must be between 0 and 1."
            )

        if self.max_generations < 1:
            raise ValueError(
                "Maximum generations must be at least 1."
            )

        if not 0 <= self.elite_count < self.population_size:
            raise ValueError(
                "Elite count must be non-negative and smaller "
                "than population size."
            )

        if not 2 <= self.tournament_size <= self.population_size:
            raise ValueError(
                "Tournament size must be between 2 and population size."
            )
