"""Pinned DGM outer-loop software-in-the-loop experiment; no LLM or Docker.

The complete original outer main and archive qualification run in a separate
process. Only the unavailable self-improvement service and Docker logging
boundary are simulated. No claim about SWE-bench or full external RSI.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from time import perf_counter_ns
import types

from .discovery import Dataset, Observation
from .engine import Expression
from .v11_native_benchmark import RADICES, expression, build_dataset

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_ROOT = ROOT / 'third_party/dgm/upstream'
UPSTREAM_COMMIT = 'a565fd2d1dca504ef5104a7cc0f3bdc4ab9b4fd2'
PINS = {'DGM_outer.py': '7cd0d2176d91a6346604c79a872cbc0b30454569',
        'utils/evo_utils.py': '1294d6bc8ae81a97e5cee378d29b49846044ff6b',
        'utils/common_utils.py': 'f0bc3aa9f3a9245088b31ecca42e3e648ffef287'}
METHODS = ('omega-elite', 'dgm-outer-sim')
TASKS = ('iris', 'diabetes')
SEEDS = (4101, 4102, 4103)
TOLERANCE = 0.05


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _sha(value):
    return hashlib.sha256(_wire(value)).hexdigest()


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def verify_upstream(root):
    actual = {}
    for name, pin in PINS.items():
        p = Path(root) / name
        if p.is_symlink() or not p.is_file():
            raise ValueError('missing or unsafe upstream source')
        raw = p.read_bytes()
        digest = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        if digest != pin:
            raise ValueError(f'upstream source mismatch: {name}')
        actual[name] = digest
    return actual


class Evaluator:
    def __init__(self, rows):
        self.rows = rows
        self.trace = []
        self.calls = 0

    def score(self, genome, ident, parent):
        expr = Expression(expression(genome))
        if expr.count != 7 or expr.operations != 3:
            raise RuntimeError('unequal AST work')
        errors, resolved, unresolved = [], [], []
        for i, p in enumerate(self.rows):
            error = expr.evaluate(float(p.x), float(p.y)) - p.z
            errors.append(error ** 2)
            (resolved if abs(error) <= TOLERANCE else unresolved).append(str(i))
            self.calls += 1
        loss = math.sqrt(math.fsum(errors) / len(errors))
        record = {'run_id': ident, 'parent_commit': parent, 'genome': list(genome),
                  'expression': expression(genome), 'rmse': loss,
                  'overall_performance': {'accuracy_score': len(resolved)/len(errors),
                      'total_submitted_instances': len(errors), 'total_resolved_ids': resolved,
                      'total_unresolved_ids': unresolved, 'total_emptypatch_ids': []}}
        self.trace.append(record)
        return record


def _rank(r):
    return (-r['overall_performance']['accuracy_score'], r['rmse'], r['expression'], r['run_id'])


def _mutate(rng, parent, index):
    if parent is None or index % 3 == 0:
        return tuple(rng.randrange(n) for n in RADICES)
    child = list(parent['genome'])
    j = rng.randrange(len(RADICES))
    # guaranteed changed gene except periodic independent restart
    child[j] = (child[j]+rng.randrange(1,RADICES[j])) % RADICES[j]
    return tuple(child)


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_wire(value))


def _read(path):
    return json.loads(path.read_bytes())


def _result(e, archive, generations, mode):
    winner = min(archive, key=_rank)
    return {'genome': winner['genome'], 'expression': winner['expression'],
            'training_rmse': winner['rmse'], 'training_accuracy': winner['overall_performance']['accuracy_score'],
            'evaluations': len(e.trace), 'train_calls': e.calls, 'train_nodes': 7*e.calls,
            'archive_size': len(archive), 'generations': generations,
            'rejected': len(e.trace)-len(archive), 'trace_sha256': _sha(e.trace),
            'archive_sha256': _sha([r['run_id'] for r in archive]), 'mode': mode}


def _omega(rows, seed, budget):
    e, rng, selector = Evaluator(rows), random.Random(seed), random.Random(seed ^ 0xD6A)
    archive = []
    for i in range(budget):
        parent = selector.choice(sorted(archive,key=_rank)[:12]) if archive else None
        archive.append(e.score(_mutate(rng,parent,i),'initial' if i==0 else f'child-{i:04d}',
                               parent['run_id'] if parent else None))
    return _result(e,archive,budget-1,'NATIVE-ADAPTER')


def _worker(rows, seed, budget, fault_at):
    # This function is invoked only inside the isolated worker process.
    verify_upstream(UPSTREAM_ROOT)
    e, rng = Evaluator(rows), random.Random(seed)
    initial = e.score(_mutate(rng,None,0),'initial',None)
    _write(Path('initial_polyglot/metadata.json'),initial)
    ids = [str(i) for i in range(len(rows))]
    _write(Path('polyglot/subsets/small.json'),ids)
    _write(Path('polyglot/subsets/medium.json'),[])
    # Only external service boundaries are replaced. The real source imports,
    # choose/filter/update and main, and real metadata parser run unchanged.
    def forbidden(*args, **kwargs):
        raise RuntimeError('unmodeled upstream provider call')

    def self_improve(*, parent_commit, output_dir, entry, test_task_list, **kwargs):
        i = len(e.trace)
        if not 1 <= i < budget or test_task_list != ids or entry not in ids:
            raise RuntimeError('provider contract or budget violated')
        parent = _read(Path(output_dir)/parent_commit/'metadata.json')
        ident = f'child-{i:04d}'
        result = e.score(_mutate(rng,parent,i),ident,parent_commit)
        stored = json.loads(_wire(result))
        if i == fault_at:
            # Simulate incomplete evaluation metadata, not successful work.
            stored['overall_performance']['total_submitted_instances'] = len(ids)-1
        _write(Path(output_dir)/ident/'metadata.json',stored)
        return stored

    def setup_logger(path):
        logger = logging.Logger('dgm-sil')
        handler = logging.FileHandler(path)
        logger.addHandler(handler)
        return logger

    def shim(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        sys.modules[name] = m

    shim('prompts', __path__=[])
    shim('prompts.self_improvement_prompt', find_selfimprove_eval_logs=forbidden)
    shim('self_improve_step', self_improve=self_improve)
    shim('utils.docker_utils', setup_logger=setup_logger)
    sys.path.insert(0,str(UPSTREAM_ROOT))
    import DGM_outer
    random.seed(seed ^ 0xD6A)
    # Single worker and one attempt per generation give a deterministic order.
    # The upstream parser has a concatenated choices literal; use its default.
    sys.argv = ['DGM_outer.py','--max_generation',str(budget-1),'--selfimprove_size','1',
                '--selfimprove_workers','1','--polyglot','--shallow_eval','--no_full_eval']
    DGM_outer.main()
    dirs = list(Path('output_dgm').iterdir())
    if len(dirs)!=1 or len(e.trace)!=budget:
        raise RuntimeError('outer loop did not execute exact budget')
    from utils.evo_utils import load_dgm_metadata
    state = load_dgm_metadata(str(dirs[0]/'dgm_metadata.jsonl')) if budget>1 else []
    archive_ids = state[-1]['archive'] if state else ['initial']
    if len(state)!=budget-1 or len(archive_ids)!=budget-(fault_at is not None):
        raise RuntimeError('unexpected upstream archive or generation count')
    for i, generation in enumerate(state):
        ident=f'child-{i+1:04d}'
        expected=[] if i+1==fault_at else [ident]
        if (generation['generation']!=i or generation['children']!=[ident]
                or generation['children_compiled']!=expected
                or len(generation['selfimprove_entries'])!=1):
            raise RuntimeError('upstream state or qualification mismatch')
    archive = [_read(dirs[0]/ident/'metadata.json') for ident in archive_ids]
    result = _result(e,archive,len(state),'DETERMINISTIC-SIMULATION')
    result['outer_state_sha256'] = _sha(state)
    return result


def run(data, seed, method, budget, *, fault_at=None):
    if (type(data) is not Dataset or not _int(seed,0,2**32-1) or method not in METHODS
            or not _int(budget,1,65) or not 1<=len(data.train)<=512
            or not 1<=len(data.holdout)<=512 or budget*len(data.train)>33280
            or (fault_at is not None and (method!=METHODS[1] or not _int(fault_at,1,budget-1)))):
        raise ValueError('invalid outer benchmark input')
    if method==METHODS[0]:
        result=_omega(data.train,seed,budget)
    else:
        verify_upstream(UPSTREAM_ROOT)
        with tempfile.TemporaryDirectory(prefix='omega-dgm-sil-') as tmp:
            env={'PATH':os.defpath,'PYTHONPATH':str(ROOT),'PYTHONHASHSEED':'0','LC_ALL':'C.UTF-8'}
            request={'rows':[asdict(p) for p in data.train],'seed':seed,'budget':budget,'fault_at':fault_at}
            completed=subprocess.run([sys.executable,'-m','omega_x_evolution.v11_dgm_outer','--worker'],cwd=tmp,env=env,
                       input=_wire(request),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=True)
            result=json.loads(completed.stdout)
    if result['evaluations']!=budget or result['train_calls']!=budget*len(data.train):
        raise RuntimeError('incomplete evaluator budget')
    held=Evaluator(data.holdout)
    h=held.score(tuple(result['genome']),'holdout',None)
    return {**result,'method':method,'seed':seed,'dataset_sha256':data.digest(),
            'holdout_rmse':h['rmse'],'holdout_accuracy':h['overall_performance']['accuracy_score'],
            'holdout_calls':held.calls,'release_authorized':False}


def campaign(*, tasks=TASKS,seeds=SEEDS,budget=49):
    if (type(tasks) is not tuple or not tasks or len(set(tasks))!=len(tasks) or any(t not in TASKS for t in tasks)
            or type(seeds) is not tuple or not 1<=len(seeds)<=8 or len(set(seeds))!=len(seeds)
            or any(not _int(s,0,2**32-1) for s in seeds) or not _int(budget,2,65)):
        raise ValueError('invalid campaign')
    data=[(t,*build_dataset(t)) for t in tasks]
    pairs=[]
    for task,work,meta in data:
        for seed in seeds:
            order=METHODS if len(pairs)%2==0 else METHODS[::-1]
            results,timings={},[]
            for method in order+order[::-1]:
                start=perf_counter_ns()
                r=run(work,seed,method,budget)
                timings.append({'method':method,'wall_ns':perf_counter_ns()-start})
                if method in results and results[method]!=r:
                    raise RuntimeError('deterministic replay diverged')
                results[method]=r
            if len({r['train_nodes'] for r in results.values()})!=1 or work.digest()!=meta['dataset_sha256']:
                raise RuntimeError('common budget or frozen dataset mismatch')
            pairs.append({'task':task,'seed':seed,'results':results,'timings':timings})
    manifest=[m for _,_,m in data]
    return {'schema':'omega-v11-dgm-outer-sil-v1','upstream_commit':UPSTREAM_COMMIT,
            'normalized_git_blobs':PINS,'manifest':manifest,'manifest_sha256':_sha(manifest),
            'budget':budget,'pairs':pairs,'external_systems_compared':[],
            'external_outer_loop_executed':True,'release_authorized':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker',action='store_true')
    p.add_argument('--budget',type=int,default=49)
    a=p.parse_args()
    if a.worker:
        raw=sys.stdin.buffer.read((1<<20)+1)
        if len(raw)>1<<20:
            p.error('worker request exceeds limit')
        request=json.loads(raw)
        if (type(request) is not dict or set(request)!={'rows','seed','budget','fault_at'}
                or type(request['rows']) is not list or not 1<=len(request['rows'])<=512
                or not _int(request['seed'],0,2**32-1) or not _int(request['budget'],1,65)
                or (request['fault_at'] is not None and not _int(request['fault_at'],1,request['budget']-1))):
            p.error('invalid worker request')
        rows=tuple(Observation(**r) for r in request['rows'])
        print(json.dumps(_worker(rows,request['seed'],request['budget'],request['fault_at']),allow_nan=False))
    else:
        print(json.dumps(campaign(budget=a.budget),sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
