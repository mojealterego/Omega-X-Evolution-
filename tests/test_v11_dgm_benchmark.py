from dataclasses import replace
import math
import random

import pytest
from omega_x_evolution.discovery import TASKS, discover, fixture
from omega_x_evolution.v11_dgm_benchmark import (
    METHODS, _dgm_parents, _loss, campaign, run,
)
from omega_x_evolution.engine import Expression


@pytest.mark.parametrize('task', TASKS)
def test_omega_arm_matches_existing_discovery(task):
    data = fixture(task, seed=20261130)
    a = run(data, 20261130, 128, 'omega')
    b = discover(data, seed=20261130, budget=128)
    for k in ('expression','training_rmse','holdout_rmse','attempts','unique_attempts',
              'valid_candidates','first_exact_attempt','operations','nodes','empirical_match'):
        assert a[k] == b[k]


def test_original_dgm_distribution():
    archive = {'a': {'accuracy_score': .2, 'children_count': 0},
               'b': {'accuracy_score': .8, 'children_count': 3},
               'c': {'accuracy_score': .5, 'children_count': 10}}
    weights = [1/(1+math.exp(-10*(a['accuracy_score']-.5)))/(1+a['children_count'])
               for a in archive.values()]
    expected = random.Random(4).choices(list(archive), weights, k=100)
    assert _dgm_parents(archive, 100, random.Random(4)) == expected


@pytest.mark.parametrize('method', METHODS)
def test_holdout_isolated_and_accounting(method):
    data = fixture('ratio', seed=20261130)
    changed = replace(data, holdout=tuple(replace(p,z=p.z+10) for p in data.holdout))
    a = run(data, 20261130, 80, method)
    b = run(changed, 20261130, 80, method)
    assert a['expression'] == b['expression']
    assert a['trace_sha256'] == b['trace_sha256']
    assert a['holdout_rmse'] != b['holdout_rmse']
    assert a['holdout_evaluations'] == 1
    assert 0 < a['training_observation_calls'] <= 80*len(data.train)
    assert a['training_evaluations'] <= a['unique_attempts'] <= a['attempts']
    assert a['selector_calls'] > 0


def test_numeric_failure_charged():
    rows = fixture('sum', seed=1).train
    assert _loss(Expression('x/0'), rows) == (None, 1)


def test_abba_and_replay():
    before = random.getstate()
    report = campaign(seeds=(42,43), tasks=('ratio',), budget=64)
    assert random.getstate() == before
    again = campaign(seeds=(42,43), tasks=('ratio',), budget=64)
    assert report['manifest_sha256'] == again['manifest_sha256']
    assert report['external_systems_compared'] == []
    for i, (a,b) in enumerate(zip(report['pairs'],again['pairs'])):
        assert a['results'] == b['results']
        x,y = METHODS if i==0 else METHODS[::-1]
        assert [t['method'] for t in a['timings']] == [x,y,y,x]
        assert all(t['cpu_ns'] >= 0 and t['wall_ns'] >= 0 for t in a['timings'])
        assert all(r['dataset_sha256'] == report['manifest'][i]['dataset_sha256'] for r in a['results'].values())


@pytest.mark.parametrize('kwargs',[{'seeds':(1,1)},{'seeds':(True,)},{'tasks':('bad',)},
                                    {'budget':63},{'budget':513},{'budget':True}])
def test_invalid_campaign(kwargs):
    with pytest.raises(ValueError):
        campaign(**kwargs)
