"""Independent winner audit for the three measured-data v11 campaigns.

Recomputes dataset commitments, fixed-genome predictions and winner metrics.
Historical work counters and timing order are checked, not replayed. A caller
pin binds report bytes but is not a signature. No release or promotion authority.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import hmac
import io
import json
import math
import operator
from pathlib import Path
import random
import re
import zlib

MAX_COMPRESSED = 1 << 20
MAX_JSON = 4 << 20
ATOMS = ('x', 'y', '0', '1', '2', '0.5')
OPS = ('+', '-', '*')
OPERATIONS = (operator.add, operator.sub, operator.mul)
SPECS = {
    'omega-v11-native-optimizer-v1': (('omega-elite-adapter', 'optuna-tpe', 'optuna-random'), (3101,3102,3103), 96, 'native'),
    'omega-v11-dgm-outer-sil-v1': (('omega-elite', 'dgm-outer-sim'), (4101,4102,4103), 49, 'dgm'),
    'omega-v11-alphaevolve-sil-v1': (('omega', 'alpha-greedy', 'alpha-islands'), (5101,5102,5103), 49, 'alpha'),
}
UPSTREAM = {'dgm':'a565fd2d1dca504ef5104a7cc0f3bdc4ab9b4fd2',
            'alpha':'c42694909d50f92cb01c2d50916f022b1c7e74d1'}


def _wire(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _sha(x):
    return hashlib.sha256(_wire(x)).hexdigest()


def _require(condition, what):
    if not condition:
        raise ValueError(what)


def _same(actual, expected, what):
    _require(_wire(actual) == _wire(expected), what)


def _hash(v, size=64):
    return type(v) is str and len(v)==size and re.fullmatch('[0-9a-f]+',v) is not None


def _int(v, low, high):
    return type(v) is int and low <= v <= high


def _datasets():
    # Independent implementation of the published frozen data protocol.
    import sklearn
    from sklearn.datasets import load_iris, load_diabetes
    diabetes = load_diabetes(scaled=False)
    workloads = [('iris', load_iris().data[:,[0,1,2]], (10,10,10),
                  ('sepal length cm','sepal width cm','petal length cm')),
                 ('diabetes', zip(diabetes.data[:,2],diabetes.data[:,3],diabetes.target), (100,200,400),
                  ('BMI','blood pressure','one-year progression'))]
    result = {}
    for task, source, scales, columns in workloads:
        raw = [tuple(map(float,row)) for row in source]
        grouped = {}
        for row in raw:
            x,y,z = (v/s for v,s in zip(row,scales))
            grouped.setdefault((x,y),[]).append(z)
        coordinates = sorted(grouped)
        random.Random(20261201).shuffle(coordinates)
        rows = [dict(x=x,y=y,z=math.fsum(grouped[x,y])/len(grouped[x,y])) for x,y in coordinates]
        n = len(rows)*3//4
        data = dict(train=rows[:n],holdout=rows[n:])
        meta = dict(task=task,loader='sklearn.datasets.load_'+task,sklearn_version=sklearn.__version__,
                    columns=columns,scales=scales,raw_rows=len(raw),unique_coordinates=len(rows),
                    split_seed=20261201,source_sha256=_sha(raw),dataset_sha256=_sha(data),
                    train_sha256=_sha(data['train']),holdout_sha256=_sha(data['holdout']),
                    train_rows=n,holdout_rows=len(rows)-n)
        result[task] = data,meta
    return result


def _winner(genome, rows):
    _require(type(genome) is list and len(genome)==7 and
             all(_int(v,0,hi) for v,hi in zip(genome,(5,5,5,5,2,2,2))), 'invalid genome')
    a,b,c,d,p,q,r = genome
    source = f'(({ATOMS[a]}{OPS[p]}{ATOMS[b]}){OPS[r]}({ATOMS[c]}{OPS[q]}{ATOMS[d]}))'
    errors = []
    for row in rows:
        values = (row['x'],row['y'],0.,1.,2.,.5)
        prediction = OPERATIONS[r](OPERATIONS[p](values[a],values[b]),OPERATIONS[q](values[c],values[d]))
        errors.append(prediction-row['z'])
    return source, math.sqrt(math.fsum(e**2 for e in errors)/len(rows)), sum(abs(e)<=.05 for e in errors)/len(rows)


def audit_payload(report):
    """Audit historical report consistency; only winner evaluations are rerun."""
    try:
        _require(type(report) is dict and len(_wire(report))<=MAX_JSON,'invalid report size or type')
        methods,seeds,budget,kind = SPECS[report['schema']]
        _same(report['budget'],budget,'wrong historical budget')
        if kind=='native':
            _same(report['external_optimizer'],'optuna','optimizer identity')
            _same(report['external_rsi_systems_compared'],[],'unsupported full-system claim')
        else:
            _same(report['upstream_commit'],UPSTREAM[kind],'upstream commit')
            _same(report['external_systems_compared'],[],'unsupported full-system claim')
            _require(report['release_authorized'] is False,'unexpected release authority')
            flag = 'external_outer_loop_executed' if kind=='dgm' else 'official_minimal_loop_executed'
            _require(report[flag] is True,'missing historical loop claim')
        datasets = _datasets()
        manifest = [meta for _,meta in datasets.values()]
        _same(report['manifest'],manifest,'dataset provenance or split mismatch')
        _same(report['manifest_sha256'],_sha(manifest),'manifest digest mismatch')
        expected = [(t,s) for t in datasets for s in seeds]
        _require(type(report['pairs']) is list and len(report['pairs'])==len(expected),'pair count')
        observations = historical_nodes = winners = runs = 0
        for i,(pair,(task,seed)) in enumerate(zip(report['pairs'],expected)):
            _same([pair['task'],pair['seed']],[task,seed],'pair identity or order')
            _same(sorted(pair['results']),sorted(methods),'method coverage')
            data,meta = datasets[task]
            order = methods if i%2==0 else methods[::-1]
            schedule = order+order[::-1]
            times = pair['timings']
            _require(type(times) is list and len(times)==len(schedule),'timing count')
            for timing,method in zip(times,schedule):
                fields = {'method','wall_ns','cpu_ns'} if kind=='native' else {'method','wall_ns'}
                _require(set(timing)==fields and timing['method']==method and
                         all(_int(timing[k],0,2**63-1) for k in fields-{'method'}),'timing fields or order')
            runs += len(times)
            for method in methods:
                r = pair['results'][method]
                source,train,acc = _winner(r['genome'],data['train'])
                _,held,held_acc = _winner(r['genome'],data['holdout'])
                _same([r['method'],r['seed'],r['dataset_sha256'],r['expression']],
                      [method,seed,meta['dataset_sha256'],source],'winner identity')
                _same([r['training_rmse'],r['holdout_rmse']],[train,held],'recomputed RMSE mismatch')
                calls = budget*meta['train_rows']
                _same([r['evaluations'],r['train_calls'],r['train_nodes'],r['holdout_calls']],
                      [budget,calls,7*calls,meta['holdout_rows']],'evaluator work accounting')
                _require(_hash(r['trace_sha256']),'trace digest syntax')
                if kind=='native':
                    _same([r['holdout_evaluations'],r['holdout_nodes']],[1,7*meta['holdout_rows']],'holdout accounting')
                    _require(_int(r['unique_genomes'],1,budget),'unique genome count')
                else:
                    _require(r['release_authorized'] is False,'unexpected winner release authority')
                    _same(r['mode'],'NATIVE-ADAPTER' if method==methods[0] else 'DETERMINISTIC-SIMULATION','mode mismatch')
                    if kind=='dgm':
                        _same([r['training_accuracy'],r['holdout_accuracy']],[acc,held_acc],'recomputed accuracy mismatch')
                        _same([r['archive_size'],r['generations'],r['rejected']],[budget,budget-1,0],'archive accounting')
                        _require(_hash(r['archive_sha256']) and (method==methods[0] or _hash(r['outer_state_sha256'])),'archive digest syntax')
                    else:
                        _same([r['attempts'],r['errors']],[budget-1,{}],'proposal accounting')
                        _require(_hash(r['proposal_sha256']),'proposal digest syntax')
                observations += meta['unique_coordinates']
                historical_nodes += 2*7*calls
                winners += 1
        return dict(schema=report['schema'],manifest_sha256=_sha(manifest),verified_winners=winners,
                    historical_runs=runs,historical_train_nodes=historical_nodes,
                    recomputed_observations=observations,recomputed_ast_equivalent_nodes=7*observations,
                    trajectory_replayed=False,release_authorized=False)
    except (KeyError,TypeError,IndexError,OverflowError,RecursionError) as exc:
        raise ValueError('malformed measured report') from exc


def _unique(pairs):
    result = {}
    for key,value in pairs:
        _require(key not in result,'duplicate JSON key')
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError('nonfinite JSON constant')


def audit_file(path, expected_sha256):
    _require(_hash(expected_sha256),'independent SHA-256 pin required')
    with Path(path).open('rb') as f:
        raw=f.read(MAX_COMPRESSED+1)
    _require(len(raw)<=MAX_COMPRESSED and hmac.compare_digest(hashlib.sha256(raw).hexdigest(),expected_sha256),'compressed digest or size mismatch')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            data=f.read(MAX_JSON+1)
        _require(len(data)<=MAX_JSON,'expanded report too large')
        report=json.loads(data.decode(),object_pairs_hook=_unique,parse_constant=_reject_constant)
    except (OSError,EOFError,UnicodeError,RecursionError,zlib.error) as exc:
        raise ValueError('invalid compressed report') from exc
    return {**audit_payload(report),'source_sha256':expected_sha256}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--sha256',required=True)
    args=p.parse_args()
    try:
        result=audit_file(args.path,args.sha256)
    except (ValueError,OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result,sort_keys=True,allow_nan=False))


if __name__=='__main__':
    main()
