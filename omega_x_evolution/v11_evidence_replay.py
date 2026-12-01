"""Replay historical v11 benchmark evidence using the actual benchmark modules.

Only deterministic fields are recomputed. Historical CPU/wall measurements are
validated structurally, never treated as reproducible timings. A caller-pinned
SHA-256 authenticates bytes only relative to the caller's trusted pin; it is
not a signature. No release authority or full external RSI reproduction.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import gzip
import hashlib
import hmac
import io
import json
import zlib
from pathlib import Path
from statistics import median

from . import external_benchmark as shinka
from . import v11_dgm_benchmark as dgm
from . import v11_native_benchmark as native
from . import v11_open_benchmark as oe

MAX_COMPRESSED = 1 << 20
MAX_JSON = 4 << 20
SHINKA_SCHEMA = 'omega-v11-selector-comparison-v1'
DGM_SCHEMA = 'omega-v11-dgm-selector-abba-v1'
COMPACT_SCHEMA = 'omega-v11-dgm-evidence-v1'
OPEN_SCHEMA = 'omega-v11-openevolve-weighting-v1'
NATIVE_SCHEMA = 'omega-v11-native-optimizer-v1'
MANIFEST_COLUMNS = ('task', 'seed', 'dataset_sha256', 'train_sha256', 'holdout_sha256')
RESULT_COLUMNS = ('training_rmse', 'holdout_rmse', 'expression', 'operations', 'nodes',
                  'unique_attempts', 'valid_candidates', 'training_evaluations',
                  'training_observation_calls', 'holdout_observation_calls', 'selector_calls',
                  'first_exact_attempt', 'empirical_match', 'trace_sha256')
TIMING_COLUMNS = ('method_index', 'cpu_ns', 'wall_ns')


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def _same(actual, expected, what):
    if _wire(actual) != _wire(expected):
        raise ValueError(f'{what} mismatch')


def _sha(value):
    return hashlib.sha256(_wire(value)).hexdigest()


def _pin(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def _raw_sha(report):
    return hashlib.sha256((json.dumps(report, sort_keys=True, allow_nan=False)+'\n').encode()).hexdigest()


def _timings(rows, expected):
    if type(rows) is not list or len(rows) != len(expected):
        raise ValueError('timing record count')
    for r, e in zip(rows, expected):
        if (type(r) is not dict or set(r) != {'method', 'cpu_ns', 'wall_ns'}
                or r['method'] != e['method']
                or any(type(r[k]) is not int or not 0 <= r[k] < 2**63 for k in ('cpu_ns','wall_ns'))):
            raise ValueError('invalid timing record or counterbalanced order')


def _projection(report):
    out = deepcopy(report)
    out.pop('median_cpu_ns', None)
    for pair in out['pairs']:
        pair.pop('timings')
    return out


def _compare_report(stored, fresh):
    if type(stored) is not dict or set(stored) != set(fresh):
        raise ValueError('historical report fields')
    if len(stored['pairs']) != len(fresh['pairs']):
        raise ValueError('pair count')
    _same(_projection(stored), _projection(fresh), 'deterministic report')
    for p, q in zip(stored['pairs'], fresh['pairs']):
        _timings(p['timings'], q['timings'])
    if 'median_cpu_ns' in stored:
        _same(stored['median_cpu_ns'], _medians(stored), 'historical median')


def _medians(report):
    return {method: median(t['cpu_ns'] for p in report['pairs'] for t in p['timings']
                           if t['method'] == method) for method in dgm.METHODS}


def _ordered(values):
    return tuple(dict.fromkeys(values))


def _dgm_full(reports):
    if len(reports) != 2 or any(type(r) is not dict or r.get('schema') != DGM_SCHEMA for r in reports):
        raise ValueError('expected two full DGM reports')
    first = reports[0]
    fresh = dgm.campaign(seeds=tuple(first['seeds']), tasks=tuple(first['tasks']), budget=first['budget'])
    for r in reports:
        _compare_report(r, fresh)
    return fresh, sum(len(p['timings']) for r in reports for p in r['pairs'])


def _dgm_compact(report):
    _same(sorted(report), sorted(('schema','manifest_sha256','budget','methods','result_columns',
          'manifest_columns','timing_columns','rows','report_sha256')), 'compact fields')
    _same(report['methods'], dgm.METHODS, 'methods')
    _same(report['manifest_columns'], MANIFEST_COLUMNS, 'manifest columns')
    _same(report['result_columns'], RESULT_COLUMNS, 'result columns')
    _same(report['timing_columns'], TIMING_COLUMNS, 'timing columns')
    rows = report['rows']
    if type(rows) is not list or not 1 <= len(rows) <= 40:
        raise ValueError('compact row count')
    for row in rows:
        if (type(row) is not list or len(row) != 3 or type(row[0]) is not list
                or len(row[0]) != len(MANIFEST_COLUMNS) or type(row[1]) is not list
                or len(row[1]) != 2 or type(row[2]) is not list or len(row[2]) != 2):
            raise ValueError('compact row shape')
    tasks = _ordered(row[0][0] for row in rows)
    seeds = _ordered(row[0][1] for row in rows)
    fresh = dgm.campaign(seeds=seeds,tasks=tasks,budget=report['budget'])
    _same(report['manifest_sha256'], fresh['manifest_sha256'], 'manifest digest')
    if len(rows) != len(fresh['pairs']):
        raise ValueError('compact pair count')
    old = [deepcopy(fresh), deepcopy(fresh)]
    for i, (row, m, pair) in enumerate(zip(rows, fresh['manifest'], fresh['pairs'])):
        _same(row[0], [m[k] for k in MANIFEST_COLUMNS], 'manifest row')
        _same(row[1], [[pair['results'][a][k] for k in RESULT_COLUMNS] for a in dgm.METHODS], 'compact results')
        for j, times in enumerate(row[2]):
            if type(times) is not list or len(times) != len(pair['timings']):
                raise ValueError('compact timing count')
            decoded = []
            for t in times:
                if (type(t) is not list or len(t) != 3 or type(t[0]) is not int
                        or not 0 <= t[0] < len(dgm.METHODS)):
                    raise ValueError('compact timing method index')
                decoded.append(dict(method=dgm.METHODS[t[0]],cpu_ns=t[1],wall_ns=t[2]))
            _timings(decoded,pair['timings'])
            old[j]['pairs'][i]['timings'] = decoded
    for r in old:
        r['median_cpu_ns'] = _medians(r)
    _same(report['report_sha256'], [_raw_sha(r) for r in old], 'reconstructed original report digest')
    return fresh, sum(len(p['timings']) for r in old for p in r['pairs'])


def _open(wrapper):
    if set(wrapper) != {'first','second_timings'} or wrapper['first']['schema'] != OPEN_SCHEMA:
        raise ValueError('OpenEvolve evidence schema')
    first = wrapper['first']
    tasks = _ordered(r[0] for r in first['manifest'])
    seeds = _ordered(r[1] for r in first['manifest'])
    fresh = oe.campaign(seeds=seeds,tasks=tasks,attempt_cap=first['attempt_cap'],node_cap=first['node_cap'])
    _compare_report(first,fresh)
    second = wrapper['second_timings']
    if type(second) is not list or len(second) != len(fresh['pairs']):
        raise ValueError('second timing count')
    for times,pair in zip(second,fresh['pairs']):
        _timings(times,pair['timings'])
    return fresh, sum(len(p['timings']) for p in first['pairs'])+sum(map(len,second))


def _native(report):
    tasks = _ordered(r['task'] for r in report['manifest'])
    seeds = _ordered(p['seed'] for p in report['pairs'])
    fresh = native.campaign(tasks=tasks,seeds=seeds,budget=report['budget'])
    _compare_report(report,fresh)
    return fresh, sum(len(p['timings']) for p in report['pairs'])


def _shinka(report):
    fresh = shinka.compare(seeds=tuple(report['seeds']),tasks=tuple(report['tasks']),budget=report['budget'])
    _same(report,fresh,'Shinka deterministic report')
    manifest = [[r['task'],r['seed'],r['dataset_sha256']] for r in fresh['runs']
                if r['strategy'] == shinka.METHODS[0]]
    return {'schema':SHINKA_SCHEMA,'verified_pairs':len(manifest),
            'verified_method_records':len(fresh['runs']),'fresh_runs':len(fresh['runs']),
            'historical_timing_records':0,'deterministic_sha256':_sha(fresh),
            'manifest_sha256':_sha(manifest),'release_authorized':False}


def verify_payload(payload):
    """Re-execute the bounded fixed campaign; return counts, never trust metrics."""
    try:
        if len(_wire(payload)) > MAX_JSON:
            raise ValueError('evidence JSON too large')
        if type(payload) is dict and payload.get('schema') == SHINKA_SCHEMA:
            return _shinka(payload)
        if type(payload) is list:
            fresh, historical = _dgm_full(payload)
        elif type(payload) is dict and payload.get('schema') == COMPACT_SCHEMA:
            fresh, historical = _dgm_compact(payload)
        elif type(payload) is dict and payload.get('schema') == NATIVE_SCHEMA:
            fresh, historical = _native(payload)
        elif type(payload) is dict and 'first' in payload:
            fresh, historical = _open(payload)
        else:
            raise ValueError('unsupported evidence schema')
    except (KeyError, TypeError, IndexError, OverflowError, RecursionError) as exc:
        raise ValueError('malformed benchmark evidence') from exc
    pairs = fresh['pairs']
    return {'schema':fresh['schema'],'verified_pairs':len(pairs),
            'verified_method_records':sum(len(p['results']) for p in pairs),
            'fresh_runs':sum(len(p['timings']) for p in pairs),
            'historical_timing_records':historical,
            'deterministic_sha256':_sha(_projection(fresh)),
            'manifest_sha256':fresh['manifest_sha256'],
            'release_authorized':False}


def _unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError('duplicate JSON key')
        result[k] = v
    return result


def _reject_constant(_):
    raise ValueError('nonfinite JSON constant')


def verify_file(path: Path, expected_sha256: str):
    """Read a bounded gzip file whose SHA-256 is retained independently."""
    if not _pin(expected_sha256):
        raise ValueError('independent lowercase SHA-256 required')
    with Path(path).open('rb') as f:
        raw = f.read(MAX_COMPRESSED+1)
    if len(raw) > MAX_COMPRESSED or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected_sha256):
        raise ValueError('compressed evidence size or digest mismatch')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            data = f.read(MAX_JSON+1)
        if len(data) > MAX_JSON:
            raise ValueError('expanded evidence too large')
        payload = json.loads(data.decode('utf-8'),object_pairs_hook=_unique,parse_constant=_reject_constant)
    except (OSError, EOFError, UnicodeError, RecursionError, zlib.error) as exc:
        raise ValueError('invalid gzip or JSON evidence') from exc
    return {**verify_payload(payload),'source_sha256':expected_sha256}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--sha256',required=True)
    a = p.parse_args()
    try:
        import optuna
        optuna.logging.set_verbosity(optuna.logging.WARNING)
    except ImportError:
        pass
    try:
        result = verify_file(a.path,a.sha256)
    except (ValueError,OSError) as exc:
        p.error(str(exc))
    print(json.dumps(result,sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    main()
