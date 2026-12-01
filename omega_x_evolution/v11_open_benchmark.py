"""V11: bounded OpenEvolve weighted-selection ablation on fresh synthetic tasks.

Only weighting differs; this is not a full external-system reproduction.
Charged AST nodes are a deterministic upper bound on interpreter node visits,
not FLOPs or total CPU work. Actual CPU and wall time are measured separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from time import perf_counter_ns, process_time_ns

from .discovery import ATOMS, BINARY, Dataset, Observation, _combine, _grammar
from .engine import Expression

UPSTREAM = 'c888f9b4c8505d3694a1ca8907b5fcbeb1e1bdb7'
UPSTREAM_BLOB = '2c34b0754828e3a80f2d50023d6e0c7766e3e9d8'
METHODS = ('omega', 'openevolve-weighted')
TASKS = ('cubic', 'rational', 'interaction', 'smooth-distance')
SEEDS = (20261204, 20261205, 20261206, 20261207)


def _sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def fixture(task, seed):
    if task not in TASKS or not _int(seed, 0, 2**32-1):
        raise ValueError('invalid synthetic fixture')
    targets = {
        'cubic': lambda x,y: x*x*y+y*y*x,
        'rational': lambda x,y: x*y/(0.25+x+y),
        'interaction': lambda x,y: (x-y)*(x+y+0.5),
        'smooth-distance': lambda x,y: math.sqrt((x-y)**2+0.0625),
    }
    rng = random.Random(seed)
    rows = []
    seen = set()
    while len(rows) < 48:
        x,y = rng.random(),rng.random()
        if (x,y) not in seen:
            seen.add((x,y))
            rows.append(Observation(x,y,targets[task](x,y)))
    return Dataset(tuple(rows[:32]), tuple(rows[32:]))


def weighted_parent(pool, rng):
    # Apache-2.0: adapted positive-fitness branch of OpenEvolve
    # ProgramDatabase._sample_from_island_weighted at UPSTREAM.
    # Pool = common top-12, not an OpenEvolve database. Fitness = combined_score.
    if len(pool) == 1:
        return pool[0][3]
    weights = []
    for item in pool:
        fitness = 1/(1+item[0])
        weights.append(max(fitness, 0.001))
    total_weight = sum(weights)
    if total_weight > 0:
        weights = [w / total_weight for w in weights]
    else:
        weights = [1.0 / len(pool)] * len(pool)
    parent = rng.choices(pool, weights=weights, k=1)[0]
    return parent[3]


def _loss(expr, rows):
    calls = 0
    def errors():
        nonlocal calls
        for row in rows:
            calls += 1
            yield (expr.evaluate(float(row.x),float(row.y))-row.z)**2
    try:
        return math.sqrt(math.fsum(errors())/len(rows)), calls
    except (ArithmeticError, ValueError):
        return None, calls


def _train(rows, seed, method, attempt_cap, node_cap):
    rng = random.Random(seed)
    grammar = list(dict.fromkeys(_grammar()))
    ranking, seen, trace = [], set(), []
    charged = calls = evaluations = selections = 0
    stop = 'attempt_cap'
    for i in range(attempt_cap):
        parent = None
        if i < min(54,len(grammar)):
            source = grammar[i]
        elif i % 3 == 0:
            source = grammar[rng.randrange(len(grammar))]
        else:
            elite = [r[3] for r in ranking]
            parent = (rng.choice(elite) if method == 'omega' else weighted_parent(ranking,rng))
            selections += 1
            b = rng.choice(elite+list(ATOMS))
            source = f'abs({parent})' if rng.random()<.2 else _combine(parent,b,rng.choice(BINARY))
        event = [i+1,parent,source,'duplicate',0,0,None]
        trace.append(event)
        if source in seen:
            continue
        seen.add(source)
        try:
            expr = Expression(source)
        except ValueError:
            event[3] = 'invalid_ast'
            continue
        cost = expr.count*len(rows)
        if charged+cost > node_cap:
            event[3] = stop = 'node_budget'
            break
        charged += cost
        loss, used = _loss(expr,rows)
        calls += used
        evaluations += 1
        event[3:] = ['numeric_reject' if loss is None else 'accepted',cost,used,loss]
        if loss is not None:
            ranking.append((loss,expr.operations,expr.count,source))
            ranking.sort()
            del ranking[12:]
    loss,ops,nodes,source = ranking[0]
    return {'method':method,'seed':seed,'attempts':len(trace),'stop':stop,
            'charged_nodes':charged,'training_calls':calls,'training_evaluations':evaluations,
            'selector_calls':selections,'expression':source,'training_rmse':loss,
            'operations':ops,'nodes':nodes,'trace_sha256':_sha(trace)}


def run(data, seed, method, attempt_cap, node_cap):
    if (type(data) is not Dataset or not _int(seed,0,2**32-1) or method not in METHODS
            or not _int(attempt_cap,1,512) or not _int(node_cap,len(data.train),10**7)):
        raise ValueError('invalid benchmark input or budget')
    result = _train(data.train,seed,method,attempt_cap,node_cap)
    held, calls = _loss(Expression(result['expression']),data.holdout)
    return {**result,'dataset_sha256':data.digest(),'holdout_rmse':held,
            'holdout_evaluations':1,'holdout_calls':calls}


def campaign(seeds=SEEDS,tasks=TASKS,attempt_cap=256,node_cap=25000):
    if (type(seeds) is not tuple or not 1<=len(seeds)<=8
            or any(not _int(s,0,2**32-1) for s in seeds) or len(set(seeds))!=len(seeds)
            or type(tasks) is not tuple or not 1<=len(tasks)<=len(TASKS)
            or any(type(t) is not str or t not in TASKS for t in tasks)
            or len(set(tasks))!=len(tasks) or not _int(attempt_cap,1,512)
            or not _int(node_cap,32,100000) or len(seeds)*len(tasks)*node_cap*4>10**7):
        raise ValueError('invalid campaign')
    workloads = [(t,s,fixture(t,s)) for t in tasks for s in seeds]
    manifest = [[t,s,d.digest()] for t,s,d in workloads]
    pairs = []
    for i,(task,seed,data) in enumerate(workloads):
        x,y = METHODS if i%2==0 else METHODS[::-1]
        results,timings = {},[]
        for method in (x,y,y,x):
            cpu,wall = process_time_ns(),perf_counter_ns()
            result = run(data,seed,method,attempt_cap,node_cap)
            cpu,wall = process_time_ns()-cpu,perf_counter_ns()-wall
            if method in results and results[method]!=result:
                raise RuntimeError('deterministic replay diverged')
            results[method] = result
            timings.append({'method':method,'cpu_ns':cpu,'wall_ns':wall})
        if data.digest()!=manifest[i][2]:
            raise RuntimeError('frozen dataset changed')
        pairs.append({'task':task,'seed':seed,'dataset_sha256':data.digest(),
                      'results':results,'timings':timings})
    return {'schema':'omega-v11-openevolve-weighting-v1','manifest':manifest,
            'manifest_sha256':_sha(manifest),'attempt_cap':attempt_cap,'node_cap':node_cap,
            'pairs':pairs,'external_systems_compared':[],
            'external_component':{'repository':'algorithmicsuperintelligence/openevolve',
                                  'commit':UPSTREAM,'blob':UPSTREAM_BLOB,
                                  'component':'_sample_from_island_weighted positive-fitness branch'}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--attempt-cap',type=int,default=256)
    p.add_argument('--node-cap',type=int,default=25000)
    a=p.parse_args()
    print(json.dumps(campaign(attempt_cap=a.attempt_cap,node_cap=a.node_cap),sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
