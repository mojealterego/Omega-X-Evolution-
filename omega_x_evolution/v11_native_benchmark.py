"""V11 independent measured-data benchmark with a complete Optuna search.

Fixed balanced arithmetic trees, equal interpreter visits, no candidate code
execution. OMEGA arm is a bounded elite-search adapter, not its full RSI engine.
Optuna is an external optimizer, not a substitute for DGM/AlphaEvolve/Shinka.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import math
import random
from time import perf_counter_ns, process_time_ns

from .discovery import ATOMS, Dataset, Observation, _combine
from .engine import Expression

TASKS = ('iris', 'diabetes')
METHODS = ('omega-elite-adapter', 'optuna-tpe', 'optuna-random')
RADICES = (len(ATOMS),)*4+(3,)*3
OPS = ('+', '-', '*')
SPLIT_SEED = 20261201


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def build_dataset(task):
    """Use bundled measured data; fixed units and coordinate-group split."""
    import sklearn
    from sklearn.datasets import load_iris, load_diabetes
    if task == 'iris':
        raw = load_iris().data[:, [0, 1, 2]]
        scales = (10, 10, 10)
        columns = ('sepal length cm', 'sepal width cm', 'petal length cm')
    elif task == 'diabetes':
        d = load_diabetes(scaled=False)
        raw = list(zip(d.data[:, 2], d.data[:, 3], d.target))
        scales = (100, 200, 400)
        columns = ('BMI', 'blood pressure', 'one-year progression')
    else:
        raise ValueError('unknown measured dataset')
    raw = [tuple(float(v) for v in row) for row in raw]
    groups = {}
    for x, y, z in raw:
        groups.setdefault((x/scales[0], y/scales[1]), []).append(z/scales[2])
    # All identical feature pairs stay together. The estimand is the mean
    # response per unique coordinate, not per original patient/flower.
    coordinates = sorted(groups)
    random.Random(SPLIT_SEED).shuffle(coordinates)
    points = tuple(Observation(x, y, math.fsum(groups[x, y])/len(groups[x, y]))
                   for x, y in coordinates)
    split = 3*len(points)//4
    data = Dataset(points[:split], points[split:])
    return data, {'task': task, 'loader': 'sklearn.datasets.load_'+task,
                  'sklearn_version': sklearn.__version__, 'columns': columns,
                  'scales': scales, 'raw_rows': len(raw),
                  'unique_coordinates': len(points), 'split_seed': SPLIT_SEED,
                  'source_sha256': _sha(raw), 'dataset_sha256': data.digest(),
                  'train_sha256': _sha([asdict(p) for p in data.train]),
                  'holdout_sha256': _sha([asdict(p) for p in data.holdout]),
                  'train_rows': len(data.train), 'holdout_rows': len(data.holdout)}


def expression(genome):
    if (type(genome) is not tuple or len(genome) != len(RADICES)
            or any(not _int(v, 0, n-1) for v, n in zip(genome, RADICES))):
        raise ValueError('invalid fixed tree genome')
    a,b,c,d,p,q,r = genome
    return _combine(_combine(ATOMS[a], ATOMS[b], OPS[p]),
                    _combine(ATOMS[c], ATOMS[d], OPS[q]), OPS[r])


class _Evaluator:
    def __init__(self, rows):
        self.rows = rows
        self.trace = []
        self.elite = []
        self.calls = 0
        self.nodes = 0

    def score(self, genome):
        source = expression(genome)
        expr = Expression(source)
        if expr.count != 7 or expr.operations != 3:
            raise RuntimeError('fixed interpreter work invariant violated')
        errors = []
        for p in self.rows:
            errors.append((expr.evaluate(float(p.x), float(p.y))-p.z)**2)
            self.calls += 1
            self.nodes += expr.count
        loss = math.sqrt(math.fsum(errors)/len(errors))
        self.trace.append([genome, loss])
        self.elite.append((loss, source, genome))
        self.elite.sort()
        del self.elite[12:]
        return loss


def _train(rows, seed, method, budget):
    e = _Evaluator(rows)
    if method == 'omega-elite-adapter':
        rng = random.Random(seed)
        for i in range(budget):
            if i < 16 or i % 3 == 0:
                genome = tuple(rng.randrange(n) for n in RADICES)
            else:
                a,b = (rng.choice(e.elite)[2] for _ in range(2))
                child = [rng.choice((x,y)) for x,y in zip(a,b)]
                j = rng.randrange(len(RADICES))
                child[j] = rng.randrange(RADICES[j])
                genome = tuple(child)
            e.score(genome)
    else:
        import optuna
        sampler = (optuna.samplers.TPESampler(seed=seed, n_startup_trials=16)
                   if method == 'optuna-tpe' else optuna.samplers.RandomSampler(seed=seed))
        study = optuna.create_study(direction='minimize', sampler=sampler)
        def objective(trial):
            genome = tuple(trial.suggest_categorical(f'g{i}', list(range(n)))
                           for i,n in enumerate(RADICES))
            return e.score(genome)
        study.optimize(objective, n_trials=budget, n_jobs=1, show_progress_bar=False)
        if len(study.trials) != budget or any(t.state != optuna.trial.TrialState.COMPLETE for t in study.trials):
            raise RuntimeError('external optimizer did not complete exact budget')
    if len(e.trace) != budget or e.calls != budget*len(rows) or e.nodes != 7*e.calls:
        raise RuntimeError('evaluation accounting mismatch')
    loss, source, genome = e.elite[0]
    return {'genome': genome, 'expression': source, 'training_rmse': loss,
            'evaluations': budget, 'train_calls': e.calls, 'train_nodes': e.nodes,
            'unique_genomes': len({tuple(t[0]) for t in e.trace}), 'trace_sha256': _sha(e.trace)}


def run(data, seed, method, budget):
    if (type(data) is not Dataset or method not in METHODS or not _int(seed,0,2**32-1)
            or not _int(budget,1,256) or budget*len(data.train)>131072):
        raise ValueError('invalid benchmark input')
    result = _train(data.train,seed,method,budget)
    evaluator = _Evaluator(data.holdout)
    held = evaluator.score(result['genome'])
    return {**result, 'method': method, 'seed': seed, 'dataset_sha256': data.digest(),
            'holdout_rmse': held, 'holdout_calls': evaluator.calls,
            'holdout_nodes': evaluator.nodes, 'holdout_evaluations': 1}


def campaign(*, tasks=TASKS, seeds=(3101,3102,3103), budget=96):
    import optuna
    if (type(tasks) is not tuple or not 1<=len(tasks)<=len(TASKS)
            or any(type(t) is not str or t not in TASKS for t in tasks)
            or len(set(tasks))!=len(tasks) or type(seeds) is not tuple or not 1<=len(seeds)<=8
            or any(not _int(s,0,2**32-1) for s in seeds) or len(set(seeds))!=len(seeds)
            or not _int(budget,1,256) or len(tasks)*len(seeds)*budget*6>24000):
        raise ValueError('invalid campaign')
    workloads = [(task,*build_dataset(task)) for task in tasks]
    manifest = [meta for _,_,meta in workloads]
    pairs = []
    for task,data,meta in workloads:
        for seed in seeds:
            order = METHODS if len(pairs)%2==0 else METHODS[::-1]
            results,timings = {},[]
            for method in order+order[::-1]:
                cpu,wall = process_time_ns(),perf_counter_ns()
                r = run(data,seed,method,budget)
                timings.append({'method':method,'cpu_ns':process_time_ns()-cpu,
                                'wall_ns':perf_counter_ns()-wall})
                if method in results and results[method]!=r:
                    raise RuntimeError('deterministic replay diverged')
                results[method] = r
            if data.digest()!=meta['dataset_sha256'] or len({r['train_nodes'] for r in results.values()})!=1:
                raise RuntimeError('dataset or common evaluator work invariant failed')
            pairs.append({'task':task,'seed':seed,'results':results,'timings':timings})
    return {'schema':'omega-v11-native-optimizer-v1','external_optimizer':'optuna',
            'optuna_version':optuna.__version__,'external_rsi_systems_compared':[],
            'manifest':manifest,'manifest_sha256':_sha(manifest),'budget':budget,'pairs':pairs}


def main():
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--budget',type=int,default=96)
    a=p.parse_args()
    print(json.dumps(campaign(budget=a.budget),sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
