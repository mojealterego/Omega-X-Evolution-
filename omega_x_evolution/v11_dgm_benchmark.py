"""V11: controlled DGM selector ablation, AB/BA CPU timing, frozen holdout.

This is not a full DGM, AlphaEvolve or ShinkaEvolve reproduction. Both arms
execute the same OMEGA expression interpreter, grammar and scoring. Only the
first-parent selection differs. No external API or candidate Python execution.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import math
import random
from statistics import median
from time import perf_counter_ns, process_time_ns

from .discovery import ATOMS, BINARY, TASKS, Dataset, _combine, _grammar, fixture
from .engine import Expression

DGM_COMMIT = 'a565fd2d1dca504ef5104a7cc0f3bdc4ab9b4fd2'
DGM_BLOB = '2c87f4bdc303d0ab3c4ad2333b03ecf0a74392be'
METHODS = ('omega', 'dgm-selector')
DEFAULT_SEEDS = (20261130, 20261201, 20261202, 20261203)


def _dgm_parents(candidates, selfimprove_size, random):
    # Apache-2.0: original score_child_prop branch from DGM_outer.py at
    # DGM_COMMIT, moved into a function; RNG injected instead of global state.
    commits = list(candidates.keys())
    scores = [candidates[commit]['accuracy_score'] for commit in commits]
    scores = [1 / (1 + math.exp(-10*(score-0.5))) for score in scores]
    children_counts = [candidates[commit]['children_count'] for commit in commits]
    children_counts = [1 / (1 + count) for count in children_counts]
    probabilities = [score * count for score, count in zip(scores, children_counts)]
    probabilities = [prob / sum(probabilities) for prob in probabilities]
    parent_commits = random.choices(commits, probabilities, k=selfimprove_size)
    return parent_commits


def _loss(expr, rows):
    calls = 0
    def errors():
        nonlocal calls
        for row in rows:
            calls += 1
            yield (expr.evaluate(float(row.x), float(row.y))-row.z)**2
    try:
        return math.sqrt(math.fsum(errors())/len(rows)), calls
    except (ArithmeticError, ValueError):
        return None, calls


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _validate(seeds, tasks, budget):
    if (type(seeds) is not tuple or not 1 <= len(seeds) <= 8
            or any(type(s) is not int or not 0 <= s < 2**32 for s in seeds)
            or len(set(seeds)) != len(seeds)
            or type(tasks) is not tuple or not 1 <= len(tasks) <= len(TASKS)
            or any(type(t) is not str or t not in TASKS for t in tasks)
            or len(set(tasks)) != len(tasks)
            or type(budget) is not int or not 64 <= budget <= 512
            or len(seeds)*len(tasks)*4*budget > 100000):
        raise ValueError('invalid paired campaign')


def run(data: Dataset, seed: int, budget: int, method: str):
    _validate((seed,), (TASKS[0],), budget)
    if type(data) is not Dataset or method not in METHODS:
        raise ValueError('invalid workload or arm')
    # Training receives no holdout. The trusted evaluator scores one winner.
    result = _train(data.train, seed, budget, method)
    held, calls = _loss(Expression(result['expression']), data.holdout)
    return {**result, 'dataset_sha256': data.digest(), 'holdout_rmse': held,
            'holdout_evaluations': 1, 'holdout_observation_calls': calls,
            'empirical_match': held is not None and held <= 1e-12
            and result['training_rmse'] <= 1e-12}


def _train(rows, seed, budget, method):
    rng = random.Random(seed)
    grammar = list(dict.fromkeys(_grammar()))
    ranking = []
    archive = {}
    seen = set()
    trace = []
    valid = calls = evaluations = selector_calls = 0
    first_exact = None
    for i in range(budget):
        parent = None
        if i < min(54, len(grammar)):
            source = grammar[i]
        elif i % 3 == 0:
            source = grammar[rng.randrange(len(grammar))]
        else:
            elite = [r[3] for r in ranking]
            parent = (rng.choice(elite) if method == 'omega'
                      else _dgm_parents(archive, 1, rng)[0])
            selector_calls += 1
            b = rng.choice(elite + list(ATOMS))
            source = f'abs({parent})' if rng.random() < .2 else _combine(parent, b, rng.choice(BINARY))
        event = [i+1, parent, source, 'duplicate', 0, None]
        trace.append(event)
        if source in seen:
            continue
        seen.add(source)
        try:
            expr = Expression(source)
        except ValueError:
            event[3] = 'invalid_ast'
            continue
        loss, used = _loss(expr, rows)
        calls += used
        evaluations += 1
        event[3:] = ['numeric_reject' if loss is None else 'accepted', used, loss]
        if loss is None:
            continue
        valid += 1
        if loss <= 1e-12 and first_exact is None:
            first_exact = i+1
        ranking.append((loss, expr.operations, expr.count, source))
        ranking.sort()
        del ranking[12:]
        archive[source] = {'accuracy_score': 1/(1+loss), 'children_count': 0}
        if parent is not None:
            archive[parent]['children_count'] += 1
    loss, ops, nodes, source = ranking[0]
    return {'method': method, 'seed': seed, 'attempts': budget,
            'unique_attempts': len(seen), 'valid_candidates': valid,
            'training_evaluations': evaluations, 'training_observation_calls': calls,
            'selector_calls': selector_calls, 'first_exact_attempt': first_exact,
            'expression': source, 'operations': ops, 'nodes': nodes,
            'training_rmse': loss, 'trace_sha256': _sha(trace)}


def campaign(*, seeds=DEFAULT_SEEDS, tasks=TASKS, budget=128):
    _validate(seeds, tasks, budget)
    workloads = [(task, seed, fixture(task, seed=seed)) for task in tasks for seed in seeds]
    manifest = [{'task': task, 'seed': seed, 'dataset_sha256': data.digest(),
                 'train_sha256': _sha([asdict(p) for p in data.train]),
                 'holdout_sha256': _sha([asdict(p) for p in data.holdout])}
                for task, seed, data in workloads]
    pairs = []
    for index, (task, seed, data) in enumerate(workloads):
        a, b = METHODS if index % 2 == 0 else METHODS[::-1]
        schedule = (a,b,b,a)
        observations = []
        expected = {}
        for method in schedule:
            cpu, wall = process_time_ns(), perf_counter_ns()
            result = run(data, seed, budget, method)
            cpu, wall = process_time_ns()-cpu, perf_counter_ns()-wall
            if method in expected and expected[method] != result:
                raise RuntimeError('deterministic replay diverged')
            expected[method] = result
            observations.append({'method': method, 'cpu_ns': cpu, 'wall_ns': wall})
        if data.digest() != manifest[index]['dataset_sha256']:
            raise RuntimeError('frozen dataset changed')
        pairs.append({'task': task, 'seed': seed, 'results': expected, 'timings': observations})
    return {'schema': 'omega-v11-dgm-selector-abba-v1', 'budget': budget,
            'seeds': list(seeds), 'tasks': list(tasks), 'manifest': manifest,
            'manifest_sha256': _sha(manifest), 'pairs': pairs,
            'external_components': [{'repository': 'jennyzzt/dgm', 'commit': DGM_COMMIT,
                                     'blob': DGM_BLOB, 'component': 'score_child_prop'}],
            'external_systems_compared': [],
            'median_cpu_ns': {method: median(t['cpu_ns'] for pair in pairs for t in pair['timings']
                                            if t['method'] == method) for method in METHODS}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--budget', type=int, default=128)
    a = p.parse_args()
    print(json.dumps(campaign(budget=a.budget), sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
