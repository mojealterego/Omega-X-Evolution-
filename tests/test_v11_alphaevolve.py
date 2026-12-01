from dataclasses import replace
import shutil
import pytest
from omega_x_evolution.discovery import fixture
from omega_x_evolution.v11_alphaevolve import run, verify_sources, UPSTREAM, METHODS, campaign


def test_exact_sources():
    assert len(verify_sources(UPSTREAM)) == 7


@pytest.mark.parametrize('method', METHODS)
def test_equal_work_replay_and_holdout(method):
    data = fixture('ratio', seed=42)
    a = run(data, 42, method, 9)
    assert a == run(data, 42, method, 9)
    assert a['evaluations'] == 9 and a['attempts'] == 8
    assert a['train_nodes'] == 9*len(data.train)*7
    assert a['holdout_calls'] == len(data.holdout)
    b = run(replace(data, holdout=tuple(replace(p,z=p.z+1) for p in data.holdout)),42,method,9)
    assert a['trace_sha256'] == b['trace_sha256']
    assert a['genome'] == b['genome']
    assert a['holdout_rmse'] != b['holdout_rmse']
    assert a['release_authorized'] is False


@pytest.mark.parametrize('method', METHODS[1:])
def test_actual_loop_error_count_and_recovery(method):
    r = run(fixture('ratio', seed=42),42,method,9,fault_at=3)
    assert r['attempts'] == 8 and r['evaluations'] == 8
    assert r['errors'] == {'LLMInferenceError':1}
    assert r['train_nodes'] == 8*32*7
    assert r['mode'] == 'DETERMINISTIC-SIMULATION'


def test_tampered_source_denied(tmp_path):
    root = tmp_path/'src'
    shutil.copytree(UPSTREAM,root)
    p=root/'components/parsing_utils.py'
    p.write_bytes(p.read_bytes()+b'\n')
    with pytest.raises(ValueError): verify_sources(root)


@pytest.mark.parametrize('args',[(True,'omega',9),(42,'unknown',9),(42,'omega',1),(42,'alpha-greedy',66)])
def test_bad_request(args):
    with pytest.raises(ValueError): run(fixture('sum',seed=42),*args)


def test_small_campaign():
    r=campaign(tasks=('iris',),seeds=(42,),budget=5)
    p=r['pairs'][0]
    assert len(p['timings'])==6
    assert len({v['train_nodes'] for v in p['results'].values()})==1
    assert r['external_systems_compared']==[]
    assert r['official_minimal_loop_executed'] is True


def test_program_envelope_rejects_noncanonical_or_executable_content():
    from omega_x_evolution.v11_alphaevolve import _genome, _program, PREFIX, SUFFIX
    g=(0,1,2,3,0,1,2)
    assert _genome(_program(g)) == g
    for payload in ('__import__("os")', '(0,1,2,3,0,1,True)', '[0,1,2,3,0,1,2]', '(0,1,2,3,0,1,2)\nprint(1)'):
        with pytest.raises((ValueError,SyntaxError)): _genome(PREFIX+payload+SUFFIX)
