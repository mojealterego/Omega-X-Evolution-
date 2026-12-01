from dataclasses import replace
from pathlib import Path
import pytest
from omega_x_evolution.discovery import fixture
from omega_x_evolution.v11_dgm_outer import run, verify_upstream, UPSTREAM_ROOT


def test_pinned_upstream():
    assert len(verify_upstream(UPSTREAM_ROOT)) == 3


@pytest.mark.parametrize('method',['dgm-outer-sim','omega-elite'])
def test_equal_budget_and_replay(method):
    data=fixture('ratio',seed=42)
    a=run(data,42,method,9)
    assert a==run(data,42,method,9)
    assert a['evaluations']==9
    assert a['train_calls']==9*len(data.train)
    assert a['train_nodes']==7*a['train_calls']
    assert a['holdout_calls']==len(data.holdout)
    assert not a['release_authorized']
    changed=replace(data,holdout=tuple(replace(p,z=p.z+1) for p in data.holdout))
    b=run(changed,42,method,9)
    assert a['trace_sha256']==b['trace_sha256']
    assert a['genome']==b['genome']
    assert a['holdout_rmse']!=b['holdout_rmse']


def test_actual_outer_archive():
    a=run(fixture('ratio',seed=42),42,'dgm-outer-sim',9)
    assert a['generations']==8 and a['archive_size']==9
    assert a['rejected']==0
    assert a['mode']=='DETERMINISTIC-SIMULATION'


def test_simulated_lost_evaluation_is_filtered():
    a=run(fixture('ratio',seed=42),42,'dgm-outer-sim',9,fault_at=3)
    assert a['generations']==8 and a['archive_size']==8
    assert a['rejected']==1 and a['evaluations']==9


@pytest.mark.parametrize('seed,method,budget',[(True,'omega-elite',9),(42,'unknown',9),(42,'dgm-outer-sim',0),(42,'dgm-outer-sim',66)])
def test_bad_input(seed,method,budget):
    with pytest.raises(ValueError): run(fixture('sum',seed=42),seed,method,budget)


def test_modified_source_rejected(tmp_path):
    import shutil
    shutil.copytree(UPSTREAM_ROOT,tmp_path/'up')
    p=tmp_path/'up'/'DGM_outer.py';p.write_bytes(p.read_bytes()+b'\n')
    with pytest.raises(ValueError): verify_upstream(tmp_path/'up')


def test_cli_worker_boundary(tmp_path):
    import json
    import os
    import subprocess
    import sys
    from dataclasses import asdict
    from omega_x_evolution.v11_dgm_outer import ROOT
    data=fixture('ratio',seed=42)
    env={**os.environ,'PYTHONPATH':str(ROOT)}
    req={'rows':[asdict(p) for p in data.train],'seed':42,'budget':4,'fault_at':None}
    child=subprocess.run([sys.executable,'-m','omega_x_evolution.v11_dgm_outer','--worker'],
                         cwd=tmp_path,env=env,input=json.dumps(req),text=True,capture_output=True,timeout=30,check=True)
    assert json.loads(child.stdout)['evaluations']==4
    req['budget']=66
    denied=subprocess.run([sys.executable,'-m','omega_x_evolution.v11_dgm_outer','--worker'],
                          cwd=tmp_path,env=env,input=json.dumps(req),text=True,capture_output=True,timeout=30)
    assert denied.returncode!=0
