"""8-Queens problem solved with a genetic algorithm, plus a performance analysis."""

import random
import time

N = 8                             # number of queens and board size
MAX_FITNESS = N * (N - 1) // 2    # 28 = no conflicting pairs
POP_SIZE = 100                    # population size
MAX_GENERATIONS = 1000            # maximum number of generations
CROSSOVER_RATE = 0.9              # crossover probability
MUTATION_RATE = 0.2               # mutation probability per gene
ELITE_COUNT = 2                   # best chromosomes copied unchanged to the next generation
TOURNAMENT_SIZE = 3               # tournament size used in selection


# ---------- Encoding ----------
def create_chromosome():
    """Chromosome: array of length N. Index = column, value = row of the queen."""
    return [random.randint(0, N - 1) for _ in range(N)]

def create_population(size):
    """Create a random initial population."""
    return [create_chromosome() for _ in range(size)]

# ---------- Fitness function ----------
def count_conflicts(chromosome):
    """Count queen pairs that attack each other (same row or same diagonal)."""
    conflicts = 0
    for i in range(N):
        for j in range(i + 1, N):
            same_row = chromosome[i] == chromosome[j]
            same_diagonal = abs(chromosome[i] - chromosome[j]) == abs(i - j)
            if same_row or same_diagonal:
                conflicts += 1
    return conflicts

def fitness(chromosome):
    """Fitness = number of non-attacking pairs. Maximum value is 28."""
    return MAX_FITNESS - count_conflicts(chromosome)

# ---------- Genetic operators ----------
def tournament_selection(population):
    """Selection: pick random candidates and return the best one."""
    candidates = random.sample(population, TOURNAMENT_SIZE)
    return max(candidates, key=fitness)

def crossover(parent1, parent2):
    """Single-point crossover."""
    if random.random() < CROSSOVER_RATE:
        point = random.randint(1, N - 1)
        child1 = parent1[:point] + parent2[point:]
        child2 = parent2[:point] + parent1[point:]
        return child1, child2
    return parent1[:], parent2[:]

def mutate(chromosome):
    """Mutation: each gene gets a new random row with probability MUTATION_RATE."""
    for column in range(N):
        if random.random() < MUTATION_RATE:
            chromosome[column] = random.randint(0, N - 1)
    return chromosome

# ---------- Genetic algorithm ----------
def genetic_algorithm(pop_size=POP_SIZE, mutation_rate=None, max_generations=MAX_GENERATIONS):
    """Run the algorithm. Returns (best chromosome, generations used, fitness history)."""
    global MUTATION_RATE
    if mutation_rate is not None:
        MUTATION_RATE = mutation_rate

    population = create_population(pop_size)
    history = []  # best fitness of each generation

    for generation in range(1, max_generations + 1):
        population.sort(key=fitness, reverse=True)
        best = population[0]
        history.append(fitness(best))

        if fitness(best) == MAX_FITNESS:
            return best, generation, history

        # Elitism: copy the best chromosomes to the next generation
        new_population = [c[:] for c in population[:ELITE_COUNT]]

        while len(new_population) < pop_size:
            p1 = tournament_selection(population)
            p2 = tournament_selection(population)
            c1, c2 = crossover(p1, p2)
            new_population.append(mutate(c1))
            if len(new_population) < pop_size:
                new_population.append(mutate(c2))

        population = new_population

    population.sort(key=fitness, reverse=True)
    return population[0], max_generations, history

# ---------- Board display ----------
def print_board(chromosome):
    """Print the board in text form (Q = queen)."""
    for row in range(N):
        line = ""
        for col in range(N):
            line += " Q " if chromosome[col] == row else " . "
        print(line)

# ---------- Performance evaluation ----------
def evaluate(runs=30, pop_size=POP_SIZE, mutation_rate=MUTATION_RATE):
    """Run the algorithm several times and return success count, average generations and time."""
    generations_list = []
    success = 0
    start = time.time()
    for _ in range(runs):
        best, gen, _ = genetic_algorithm(pop_size, mutation_rate)
        if fitness(best) == MAX_FITNESS:
            success += 1
            generations_list.append(gen)
    elapsed = time.time() - start
    avg = sum(generations_list) / len(generations_list) if generations_list else 0
    return success, runs, avg, elapsed

if __name__ == "__main__":
    # Single run and final board
    best, gen, history = genetic_algorithm()
    print("Final chromosome:", best)
    print("Fitness:", fitness(best), "/", MAX_FITNESS)
    print("Generations:", gen)
    print_board(best)

    # Performance analysis with different settings
    print("\nPerformance analysis (30 runs per setting)")
    print("Population | Mutation | Success | Avg. generations | Time (s)")
    for pop in (50, 100, 200):
        for mut in (0.01, 0.05, 0.2):
            ok, runs, avg, sec = evaluate(30, pop, mut)
            print(f"{pop:10} | {mut:8} | {ok}/{runs:<4} | {avg:16.1f} | {sec:8.2f}")