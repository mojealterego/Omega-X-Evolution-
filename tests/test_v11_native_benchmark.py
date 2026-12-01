from dataclasses import replace
import math
import pytest
from omega_x_evolution.v11_native_benchmark import (
    METHODS, TASKS, build_dataset, expression, run, campaign,
)
from omega_x_evolution.engine import Expression

@pytest.mark.parametrize('task',TASKS)
def test_source_split_and_provenance(task):
    data,meta=build_dataset(task)
    assert (data,meta)==build_dataset(task)
    assert len(meta['source_sha256'])==64
    assert meta['raw_rows']>=len(data.train)+len(data.holdout)
    assert meta['unique_coordinates']==len(data.train)+len(data.holdout)
    assert not ({(r.x,r.y) for r in data.train}&{(r.x,r.y) for r in data.holdout})
    assert meta['dataset_sha256']==data.digest()

@pytest.mark.parametrize('genome',[(0,1,2,3,0,1,2),(5,5,5,5,2,2,2)])
def test_exact_interpreter_work(genome):
    e=Expression(expression(genome))
    assert e.count==7 and e.operations==3
    assert math.isfinite(e.evaluate(0.1,0.9))

@pytest.mark.parametrize('method',METHODS)
def test_fixed_budget_holdout_and_replay(method):
    data,_=build_dataset('iris')
    a=run(data,123,method,24)
    assert a==run(data,123,method,24)
    changed=replace(data,holdout=tuple(replace(p,z=p.z+3) for p in data.holdout))
    b=run(changed,123,method,24)
    assert a['genome']==b['genome'] and a['trace_sha256']==b['trace_sha256']
    assert a['holdout_rmse']!=b['holdout_rmse']
    assert a['evaluations']==24
    assert a['train_calls']==24*len(data.train)
    assert a['train_nodes']==7*a['train_calls']
    assert a['holdout_calls']==len(data.holdout)
    assert a['holdout_nodes']==7*len(data.holdout)

@pytest.mark.parametrize('bad',[(0,1,2,3,0,1), (0,1,2,6,0,1,2), (0,1,2,3,0,1,True),[0]*7])
def test_invalid_genome(bad):
    with pytest.raises(ValueError): expression(bad)

def test_campaign_actual_optimizer_and_reverse_order():
    r=campaign(tasks=('iris',),seeds=(123,),budget=16)
    p=r['pairs'][0]
    assert [t['method'] for t in p['timings']]==list(METHODS)+list(reversed(METHODS))
    assert set(p['results'])==set(METHODS)
    assert r['external_optimizer']=='optuna'
    assert len({v['train_nodes'] for v in p['results'].values()})==1
    assert r['external_rsi_systems_compared']==[]

@pytest.mark.parametrize('seed,method,budget',[(True,'omega-elite-adapter',24),(1,'bad',24),(1,'omega-elite-adapter',0)])
def test_invalid_run(seed,method,budget):
    with pytest.raises(ValueError): run(build_dataset('iris')[0],seed,method,budget)
