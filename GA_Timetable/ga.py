from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Dict, Set
import random

from data import all_slots
from fitness import compute_fitness

@dataclass
class GAConfig:
    population_size: int = 80
    generations: int = 250
    crossover_rate: float = 0.9
    mutation_rate: float = 0.25
    tournament_k: int = 3
    elitism: int = 2
    seed: int | None = 42

@dataclass
class Individual:
    chromosome: List[int]
    fitness: int = 0
    breakdown: Dict[str, int] | None = None

def _available_slots(code: str, global_forbidden: Set[int], course_forbidden: Dict[str, Set[int]]) -> List[int]:
    forb = set(global_forbidden) | set(course_forbidden.get(code, set()))
    return [s for s in all_slots() if s not in forb]

def _init_individual(course_codes: List[str], global_forbidden: Set[int], course_forbidden: Dict[str, Set[int]], fixed: Dict[str, int]) -> Individual:
    used = set(fixed.values())
    chrom = []
    for code in course_codes:
        if code in fixed:
            chrom.append(int(fixed[code]))
        else:
            avail = [s for s in _available_slots(code, global_forbidden, course_forbidden) if s not in used]
            if not avail:
                avail = [s for s in all_slots() if s not in used] or all_slots()
            pick = random.choice(avail)
            used.add(pick)
            chrom.append(pick)
    return Individual(chromosome=chrom)

def _evaluate(ind: Individual, course_codes: List[str], global_forbidden: Set[int], course_forbidden: Dict[str, Set[int]], fixed: Dict[str, int], soft: Dict[str, int], hard_penalty: int) -> Individual:
    # enforce fixed
    for i, code in enumerate(course_codes):
        if code in fixed:
            ind.chromosome[i] = int(fixed[code])
    fit, breakdown = compute_fitness(ind.chromosome, course_codes, global_forbidden, course_forbidden, soft, hard_penalty)
    ind.fitness = fit
    ind.breakdown = breakdown
    return ind

def _tournament(pop: List[Individual], k: int) -> Individual:
    return max(random.sample(pop, k=k), key=lambda x: x.fitness)

def _repair_unique(child: List[int], course_codes: List[str], fixed: Dict[str, int]) -> List[int]:
    # apply fixed genes first
    fixed_idx = set()
    for i, code in enumerate(course_codes):
        if code in fixed:
            child[i] = int(fixed[code])
            fixed_idx.add(i)

    used = set()
    dup = []
    for i, s in enumerate(child):
        if s in used:
            dup.append(i)
        else:
            used.add(s)

    replaceable = [i for i in dup if i not in fixed_idx]
    if not replaceable:
        return child

    unused = [s for s in all_slots() if s not in used]
    random.shuffle(unused)
    for i in replaceable:
        if not unused:
            break
        child[i] = unused.pop()
    return child

def _crossover(a: List[int], b: List[int]) -> Tuple[List[int], List[int]]:
    n = len(a)
    if n < 2:
        return a[:], b[:]
    cut = random.randint(1, n-1)
    return a[:cut] + b[cut:], b[:cut] + a[cut:]

def _mutate(ch: List[int], rate: float, course_codes: List[str], fixed: Dict[str, int]) -> List[int]:
    ch = ch[:]
    if random.random() >= rate:
        return ch
    mutable = [i for i, code in enumerate(course_codes) if code not in fixed]
    if not mutable:
        return ch
    if len(mutable) >= 2 and random.random() < 0.7:
        i, j = random.sample(mutable, 2)
        ch[i], ch[j] = ch[j], ch[i]
        return ch
    i = random.choice(mutable)
    used = set(ch)
    unused = [s for s in all_slots() if s not in used]
    if unused:
        ch[i] = random.choice(unused)
    return ch

def run_ga(cfg: GAConfig, course_codes: List[str], global_forbidden: Set[int], course_forbidden: Dict[str, Set[int]], fixed: Dict[str, int], soft: Dict[str, int], hard_penalty: int) -> Tuple[Individual, List[int]]:
    if cfg.seed is not None:
        random.seed(cfg.seed)

    pop = [_evaluate(_init_individual(course_codes, global_forbidden, course_forbidden, fixed), course_codes, global_forbidden, course_forbidden, fixed, soft, hard_penalty)
           for _ in range(cfg.population_size)]
    pop.sort(key=lambda x: x.fitness, reverse=True)
    best = pop[0]
    history = [best.fitness]

    for _ in range(cfg.generations):
        new_pop: List[Individual] = []
        elites = pop[:cfg.elitism]
        new_pop.extend([Individual(chromosome=e.chromosome[:], fitness=e.fitness, breakdown=e.breakdown) for e in elites])

        while len(new_pop) < cfg.population_size:
            p1 = _tournament(pop, cfg.tournament_k)
            p2 = _tournament(pop, cfg.tournament_k)

            if random.random() < cfg.crossover_rate:
                c1, c2 = _crossover(p1.chromosome, p2.chromosome)
            else:
                c1, c2 = p1.chromosome[:], p2.chromosome[:]

            c1 = _repair_unique(c1, course_codes, fixed)
            c2 = _repair_unique(c2, course_codes, fixed)

            c1 = _mutate(c1, cfg.mutation_rate, course_codes, fixed)
            c2 = _mutate(c2, cfg.mutation_rate, course_codes, fixed)

            c1 = _repair_unique(c1, course_codes, fixed)
            c2 = _repair_unique(c2, course_codes, fixed)

            new_pop.append(_evaluate(Individual(chromosome=c1), course_codes, global_forbidden, course_forbidden, fixed, soft, hard_penalty))
            if len(new_pop) < cfg.population_size:
                new_pop.append(_evaluate(Individual(chromosome=c2), course_codes, global_forbidden, course_forbidden, fixed, soft, hard_penalty))

        pop = sorted(new_pop, key=lambda x: x.fitness, reverse=True)
        if pop[0].fitness > best.fitness:
            best = pop[0]
        history.append(best.fitness)

    return best, history
