from dataclasses import replace
import random
import pytest
from omega_x_evolution.v11_open_benchmark import (
    fixture, run, campaign, weighted_parent, METHODS, TASKS,
)


def test_original_weighted_selection():
    pool = [(0.0, 1, 3, 'x'), (2.0, 1, 3, 'y'), (10000.0, 1, 3, '0')]
    weights = [max(1/(1+p[0]), 0.001) for p in pool]
    rng = random.Random(7)
    oracle = random.Random(7)
    assert [weighted_parent(pool,rng) for _ in range(50)] == [
        oracle.choices(pool, weights=[w/sum(weights) for w in weights], k=1)[0][3]
        for _ in range(50)]


@pytest.mark.parametrize('method', METHODS)
def test_frozen_holdout_and_budget(method):
    d=fixture(TASKS[0], 24)
    changed=replace(d, holdout=tuple(replace(p,z=p.z+2) for p in d.holdout))
    a=run(d,24,method,128,10000)
    b=run(changed,24,method,128,10000)
    assert a['expression']==b['expression'] and a['trace_sha256']==b['trace_sha256']
    assert a['holdout_rmse']!=b['holdout_rmse']
    assert a['attempts']<=128 and a['charged_nodes']<=10000
    assert a['training_calls']<=a['charged_nodes']
    assert a['holdout_evaluations']==1
    assert a['selector_calls']>0
    assert a==run(d,24,method,128,10000)


@pytest.mark.parametrize('method', METHODS)
def test_tight_budget_stops_before_execution(method):
    d=fixture(TASKS[0], 24)
    r=run(d,24,method,128,32)
    assert r['charged_nodes']==32 and r['training_calls']==32
    assert r['stop']=='node_budget' and r['attempts']==2


def test_campaign_counterbalance():
    a=campaign((24,25),(TASKS[0],),80,10000)
    assert a['external_systems_compared']==[]
    assert len(a['pairs'])==2
    for i,p in enumerate(a['pairs']):
        x,y=METHODS if i==0 else METHODS[::-1]
        assert [t['method'] for t in p['timings']]==[x,y,y,x]
        assert set(p['results'])==set(METHODS)
        assert all(r['dataset_sha256']==p['dataset_sha256'] for r in p['results'].values())


@pytest.mark.parametrize('args',[(True,'omega',128,10000),(1,'bad',128,10000),
    (1,'omega',0,10000),(1,'omega',128,31),(1,'omega',128,True)])
def test_invalid(args):
    with pytest.raises(ValueError): run(fixture(TASKS[0],24),*args)
