"""V11: paired offline comparison using the bundled Shinka island sampler.

Only the selection component is external; grammar, mutations and scoring are
OMEGA-X's fixed discovery workload. Not a full Shinka, DGM or AlphaEvolve run.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import sqlite3
from statistics import mean
import subprocess
import sys

from .discovery import ATOMS, TASKS, Dataset, _grammar, _mutate, _rmse, discover, fixture
from .engine import Expression

METHODS = ('enumeration', 'random', 'evolution', 'shinka-equal', 'shinka-weighted')


def _validate(seeds, tasks, budget):
    if (type(seeds) is not tuple or not 1 <= len(seeds) <= 8
            or any(type(s) is not int or not 0 <= s < 2**32 for s in seeds)
            or len(set(seeds)) != len(seeds)
            or type(tasks) is not tuple or not 1 <= len(tasks) <= len(TASKS)
            or any(type(t) is not str or t not in TASKS for t in tasks)
            or len(set(tasks)) != len(tasks)
            or type(budget) is not int or not 64 <= budget <= 512
            or len(seeds)*len(tasks)*len(METHODS)*budget > 100000):
        raise ValueError('invalid external benchmark budget or split')


def _shinka_run(data: Dataset, seed: int, budget: int, method: str):
    """Private worker-only entry; caller isolates global sampler RNGs by process."""
    import numpy as np
    from shinka.database.island_sampler import create_island_sampler

    if type(data) is not Dataset or method not in ('shinka-equal', 'shinka-weighted'):
        raise ValueError('invalid comparison component')
    _validate((seed,), (TASKS[0],), budget)
    # Shinka uses the module-global Python/NumPy RNGs. This worker is isolated
    # from the caller; each run resets both, and uses a separate mutation RNG.
    random.seed(seed)
    np.random.seed(seed)
    rng = random.Random(seed)
    grammar = list(dict.fromkeys(_grammar()))
    ranking = []
    seen = set()
    valid = selections = 0
    first_exact = None
    with closing(sqlite3.connect(':memory:')) as db:
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE programs (island_idx INTEGER NOT NULL, correct INTEGER NOT NULL, combined_score REAL NOT NULL, loss REAL NOT NULL, ops INTEGER NOT NULL, nodes INTEGER NOT NULL, source TEXT NOT NULL UNIQUE)')
        sampler = create_island_sampler(db.cursor(), db, None, method.removeprefix('shinka-'))
        for i in range(budget):
            if i < min(54, len(grammar)):
                island = i % 4
                source = grammar[i]
            else:
                initialized = [r[0] for r in db.execute('SELECT DISTINCT island_idx FROM programs WHERE correct=1 ORDER BY island_idx')]
                island = sampler.sample_island(initialized)
                if type(island) is not int or island not in initialized:
                    raise RuntimeError('invalid external selector result')
                selections += 1
                elite = [r[0] for r in db.execute('SELECT source FROM programs WHERE island_idx=? AND correct=1 ORDER BY loss,ops,nodes,source LIMIT 12', (island,))]
                source = grammar[rng.randrange(len(grammar))] if i % 3 == 0 else _mutate(rng, elite)
            if source in seen:
                continue
            seen.add(source)
            try:
                expr = Expression(source)
            except ValueError:
                continue
            loss = _rmse(expr, data.train)
            if loss is None:
                continue
            valid += 1
            if loss <= 1e-12 and first_exact is None:
                first_exact = i+1
            item = (loss, expr.operations, expr.count, source)
            ranking.append(item)
            ranking.sort()
            del ranking[12:]
            # Shinka's weighted sampler requires nonnegative fitness.
            db.execute('INSERT INTO programs VALUES (?,?,?,?,?,?,?)',
                       (island, 1, 1/(1+loss), *item))
        db.commit()
        counts = [db.execute('SELECT COUNT(*) FROM programs WHERE island_idx=?', (i,)).fetchone()[0] for i in range(4)]
    loss, ops, nodes, source = ranking[0]
    held = _rmse(Expression(source), data.holdout)
    return {'strategy': method, 'seed': seed, 'dataset_sha256': data.digest(),
            'attempts': budget, 'unique_attempts': len(seen), 'valid_candidates': valid,
            'first_exact_attempt': first_exact, 'expression': source, 'operations': ops,
            'nodes': nodes, 'training_rmse': loss, 'holdout_rmse': held,
            'holdout_evaluations': 1, 'empirical_match': held is not None and held <= 1e-12 and loss <= 1e-12,
            'selector_calls': selections, 'island_counts': counts}


def _worker(seeds, tasks, budget):
    import numpy as np
    from shinka.database import island_sampler
    _validate(seeds, tasks, budget)
    runs = []
    for task in tasks:
        for seed in seeds:
            data = fixture(task, seed=seed)
            for method in METHODS:
                result = (_shinka_run(data, seed, budget, method) if method.startswith('shinka-')
                          else discover(data, seed=seed, budget=budget, strategy=method))
                runs.append({'task': task, **result})
    index = {(r['task'], r['seed'], r['strategy']): r for r in runs}
    comparisons = []
    for method in METHODS:
        if method == 'evolution':
            continue
        diffs = []
        wins = ties = losses = missing = 0
        for task in tasks:
            for seed in seeds:
                a = index[task, seed, method]['holdout_rmse']
                b = index[task, seed, 'evolution']['holdout_rmse']
                if a is None or b is None:
                    missing += 1
                    continue
                diffs.append(a-b)
                if math.isclose(a,b,rel_tol=0,abs_tol=1e-12): ties += 1
                elif a > b: wins += 1
                else: losses += 1
        comparisons.append({'baseline': method, 'challenger': 'evolution',
                            'wins': wins, 'ties': ties, 'losses': losses, 'missing': missing,
                            'mean_rmse_reduction': mean(diffs) if diffs else None})
    return {'schema':'omega-v11-selector-comparison-v1', 'seeds': list(seeds), 'tasks': list(tasks),
            'budget': budget, 'runs': runs, 'comparisons': comparisons,
            'external_components': [{'name':'ShinkaEvolve island sampler',
                'source_sha256':sha256(Path(island_sampler.__file__).read_bytes()).hexdigest()}],
            'external_systems_compared': [], 'python':list(sys.version_info[:3]), 'numpy':np.__version__,
            'budget_unit':'proposal attempts, not measured equal compute'}


def compare(*, seeds=(81,82,83,84), tasks=TASKS, budget=128):
    """Run all methods in a dedicated process to isolate upstream global RNGs."""
    _validate(seeds, tasks, budget)
    child = subprocess.run([sys.executable, '-m', __name__ if __name__ != '__main__' else
                            'omega_x_evolution.external_benchmark', '--worker'],
                           input=json.dumps([seeds,tasks,budget]), text=True,
                           capture_output=True, check=True, timeout=180)
    return json.loads(child.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--budget', type=int, default=128)
    args = parser.parse_args()
    if args.worker:
        raw = sys.stdin.read(8193)
        if len(raw) > 8192:
            raise ValueError('benchmark wire size')
        seeds, tasks, budget = json.loads(raw)
        report = _worker(tuple(seeds), tuple(tasks), budget)
    else:
        report = compare(budget=args.budget)
    print(json.dumps(report, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
