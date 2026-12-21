"""Core operations for the N-Queens genetic algorithm."""

import random

from queens_ga.config import GAConfig


Chromosome = list[int]


def create_chromosome(
    config: GAConfig,
    rng: random.Random,
) -> Chromosome:
    """Create a random chromosome representing queen positions."""

    return rng.sample(range(config.board_size), config.board_size)


def create_population(
    config: GAConfig,
    rng: random.Random,
) -> list[Chromosome]:
    """Create an initial population of random chromosomes."""

    return [
        create_chromosome(config, rng)
        for _ in range(config.population_size)
    ]


def count_conflicts(chromosome: Chromosome) -> int:
    """Count diagonal conflicts between queens."""

    conflicts = 0

    for first in range(len(chromosome)):
        for second in range(first + 1, len(chromosome)):
            if abs(chromosome[first] - chromosome[second]) == (
                second - first
            ):
                conflicts += 1

    return conflicts


def fitness(chromosome: Chromosome) -> int:
    """Calculate the fitness score of a chromosome."""

    board_size = len(chromosome)
    max_fitness = board_size * (board_size - 1) // 2

    return max_fitness - count_conflicts(chromosome)


def tournament_selection(
    population: list[Chromosome],
    config: GAConfig,
    rng: random.Random,
) -> Chromosome:
    """Select a chromosome using tournament selection."""

    candidates = rng.sample(
        population,
        config.tournament_size,
    )

    return max(candidates, key=fitness)


def crossover(
    parent_one: Chromosome,
    parent_two: Chromosome,
    config: GAConfig,
    rng: random.Random,
) -> tuple[Chromosome, Chromosome]:
    """Create two offspring using order crossover."""

    if config.board_size < 2:
        return parent_one.copy(), parent_two.copy()

    if rng.random() >= config.crossover_rate:
        return parent_one.copy(), parent_two.copy()

    size = config.board_size
    start, end = sorted(rng.sample(range(size), 2))

    def create_child(
        first_parent: Chromosome,
        second_parent: Chromosome,
    ) -> Chromosome:
        child = [-1] * size
        child[start:end + 1] = first_parent[start:end + 1]

        remaining = [
            gene
            for gene in second_parent
            if gene not in child
        ]

        remaining_index = 0

        for index in range(size):
            if child[index] == -1:
                child[index] = remaining[remaining_index]
                remaining_index += 1

        return child

    return (
        create_child(parent_one, parent_two),
        create_child(parent_two, parent_one),
    )


def mutate(
    chromosome: Chromosome,
    config: GAConfig,
    rng: random.Random,
) -> Chromosome:
    """Mutate a chromosome by swapping two queen positions."""

    mutated = chromosome.copy()

    if config.board_size < 2:
        return mutated

    if rng.random() < config.mutation_rate:
        first, second = rng.sample(
            range(config.board_size),
            2,
        )
        mutated[first], mutated[second] = (
            mutated[second],
            mutated[first],
        )

    return mutated
