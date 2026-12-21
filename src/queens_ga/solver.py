"""Genetic algorithm solvers for the N-Queens problem."""

import random
from dataclasses import replace

from queens_ga.config import GAConfig
from queens_ga.engine import (
    Chromosome,
    create_population,
    crossover,
    fitness,
    mutate,
    tournament_selection,
)


def genetic_algorithm(
    config: GAConfig,
) -> tuple[Chromosome | None, int]:
    """Find one solution and return it with the generations used."""

    rng = random.Random(config.seed)
    population = create_population(config, rng)

    best_solution: Chromosome | None = None
    best_fitness = -1

    for generation in range(config.max_generations + 1):
        population.sort(key=fitness, reverse=True)

        current_best = population[0]
        current_fitness = fitness(current_best)

        if current_fitness > best_fitness:
            best_fitness = current_fitness
            best_solution = current_best.copy()

        max_fitness = config.board_size * (
            config.board_size - 1
        ) // 2

        if best_fitness == max_fitness:
            return best_solution, generation

        if generation == config.max_generations:
            break

        next_population = [
            chromosome.copy()
            for chromosome in population[:config.elite_count]
        ]

        while len(next_population) < config.population_size:
            parent_one = tournament_selection(
                population,
                config,
                rng,
            )
            parent_two = tournament_selection(
                population,
                config,
                rng,
            )

            child_one, child_two = crossover(
                parent_one,
                parent_two,
                config,
                rng,
            )

            child_one = mutate(child_one, config, rng)
            child_two = mutate(child_two, config, rng)

            next_population.append(child_one)

            if len(next_population) < config.population_size:
                next_population.append(child_two)

        population = next_population

    return best_solution, config.max_generations


def find_multiple_solutions(
    config: GAConfig,
    solution_count: int,
    max_attempts: int | None = None,
) -> list[tuple[Chromosome, int]]:
    """Find distinct solutions using independent algorithm runs."""

    if solution_count < 1:
        raise ValueError("Solution count must be at least 1.")

    if max_attempts is None:
        max_attempts = solution_count * 20

    if max_attempts < 1:
        raise ValueError("Maximum attempts must be at least 1.")

    solutions: list[tuple[Chromosome, int]] = []
    known_solutions: set[tuple[int, ...]] = set()

    max_fitness = config.board_size * (
        config.board_size - 1
    ) // 2

    for attempt in range(max_attempts):
        attempt_seed = (
            config.seed + attempt
            if config.seed is not None
            else None
        )

        attempt_config = replace(
            config,
            seed=attempt_seed,
        )

        solution, generations = genetic_algorithm(attempt_config)

        if solution is None or fitness(solution) != max_fitness:
            continue

        solution_key = tuple(solution)

        if solution_key in known_solutions:
            continue

        known_solutions.add(solution_key)
        solutions.append((solution, generations))

        if len(solutions) == solution_count:
            break

    return solutions
