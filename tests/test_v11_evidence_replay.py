import copy
import gzip
import hashlib
import json
from statistics import median

import optuna
import pytest
from omega_x_evolution import v11_dgm_benchmark as dgm
from omega_x_evolution import v11_native_benchmark as native
from omega_x_evolution import v11_open_benchmark as oe
from omega_x_evolution.v11_evidence_replay import verify_file, verify_payload


def canonical(value):
    return json.loads(json.dumps(value, allow_nan=False))


def report_sha(report):
    return hashlib.sha256((json.dumps(report, sort_keys=True, allow_nan=False)+'\n').encode()).hexdigest()


@pytest.fixture(scope='module')
def dgm_reports():
    args = dict(seeds=(42,43), tasks=('ratio',), budget=64)
    return canonical([dgm.campaign(**args),dgm.campaign(**args)])


@pytest.fixture(scope='module')
def open_report():
    args = dict(seeds=(42,43),tasks=('cubic',),attempt_cap=64,node_cap=4000)
    a,b=oe.campaign(**args),oe.campaign(**args)
    return canonical({'first':a,'second_timings':[p['timings'] for p in b['pairs']]})


@pytest.fixture(scope='module')
def native_report():
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    return canonical(native.campaign(tasks=('iris',),seeds=(42,),budget=16))


def compact(reports):
    first,second=reports
    methods=list(dgm.METHODS)
    mc=['task','seed','dataset_sha256','train_sha256','holdout_sha256']
    rc=['training_rmse','holdout_rmse','expression','operations','nodes','unique_attempts',
        'valid_candidates','training_evaluations','training_observation_calls',
        'holdout_observation_calls','selector_calls','first_exact_attempt','empirical_match','trace_sha256']
    rows=[]
    for m,p,q in zip(first['manifest'],first['pairs'],second['pairs']):
        timings=[[[methods.index(t['method']),t['cpu_ns'],t['wall_ns']] for t in a['timings']] for a in (p,q)]
        rows.append([[m[k] for k in mc],[[p['results'][a][k] for k in rc] for a in methods],timings])
    return {'schema':'omega-v11-dgm-evidence-v1','manifest_sha256':first['manifest_sha256'],
            'budget':first['budget'],'methods':methods,'result_columns':rc,'manifest_columns':mc,
            'timing_columns':['method_index','cpu_ns','wall_ns'],'rows':rows,
            'report_sha256':[report_sha(r) for r in reports]}


def test_dgm_full_and_compact_replay(dgm_reports):
    a=verify_payload(dgm_reports)
    b=verify_payload(compact(dgm_reports))
    assert a['verified_pairs']==b['verified_pairs']==2
    assert a['verified_method_records']==b['verified_method_records']==4
    assert a['fresh_runs']==b['fresh_runs']==8
    assert a['historical_timing_records']==b['historical_timing_records']==16
    assert a['deterministic_sha256']==b['deterministic_sha256']
    assert a['release_authorized'] is b['release_authorized'] is False


def test_open_replay(open_report):
    a=verify_payload(open_report)
    assert a['verified_pairs']==2 and a['fresh_runs']==8
    assert a['historical_timing_records']==16


def test_native_replay(native_report):
    a=verify_payload(native_report)
    assert a['verified_pairs']==1 and a['fresh_runs']==6
    assert a['verified_method_records']==3


@pytest.mark.parametrize('kind',['score','trace','manifest','missing','order','bool-time','external-system'])
def test_dgm_corruption_denied(dgm_reports,kind):
    x=copy.deepcopy(dgm_reports)
    p=x[0]['pairs'][0]
    if kind=='score': p['results']['omega']['training_rmse']=123.0
    elif kind=='trace': p['results']['omega']['trace_sha256']='f'*64
    elif kind=='manifest': x[0]['manifest'][0]['dataset_sha256']='f'*64
    elif kind=='missing': x[0]['pairs'].pop()
    elif kind=='order': p['timings'].reverse();p['timings'][0]['method']='dgm-selector'
    elif kind=='bool-time': p['timings'][0]['cpu_ns']=True
    else: x[0]['external_systems_compared']=['DGM']
    with pytest.raises(ValueError): verify_payload(x)


@pytest.mark.parametrize('kind',['columns','raw-sha','bad-index','boolean-index','manifest-sha'])
def test_compact_corruption_denied(dgm_reports,kind):
    x=compact(dgm_reports)
    if kind=='columns': x['result_columns'][0]=x['result_columns'][1]
    elif kind=='raw-sha': x['report_sha256'][0]='0'*64
    elif kind=='bad-index': x['rows'][0][2][0][0][0]=2
    elif kind=='boolean-index': x['rows'][0][2][0][0][0]=False
    else: x['manifest_sha256']='0'*64
    with pytest.raises(ValueError): verify_payload(x)


def test_open_second_timing_corruption(open_report):
    x=copy.deepcopy(open_report)
    x['second_timings'][0][0]['wall_ns']=-1
    with pytest.raises(ValueError): verify_payload(x)


def test_native_forged_budget(native_report):
    x=copy.deepcopy(native_report)
    x['pairs'][0]['results']['optuna-tpe']['train_nodes']+=1
    with pytest.raises(ValueError): verify_payload(x)


def test_pinned_file_and_bounded_json(tmp_path, dgm_reports):
    p=tmp_path/'report.json.gz'
    p.write_bytes(gzip.compress(json.dumps(dgm_reports).encode(),mtime=0))
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    assert verify_file(p,digest)['source_sha256']==digest
    with pytest.raises(ValueError): verify_file(p,'0'*64)
    for bad in (b'{"schema":1,"schema":2}',b'{"value":NaN}',b' '*((4<<20)+1)):
        raw=gzip.compress(bad,mtime=0)
        p.write_bytes(raw)
        with pytest.raises(ValueError): verify_file(p,hashlib.sha256(raw).hexdigest())


def test_shinka_replay_and_corruption():
    from omega_x_evolution import external_benchmark as shinka
    report=shinka.compare(seeds=(81,),tasks=('sum',),budget=64)
    result=verify_payload(report)
    assert result['verified_pairs']==1 and result['verified_method_records']==5
    assert result['fresh_runs']==5 and result['historical_timing_records']==0
    report['runs'][0]['holdout_rmse']=123.0
    with pytest.raises(ValueError): verify_payload(report)


def test_invalid_deflate(tmp_path):
    raw=bytes.fromhex('1f8b08000000000000ff07')+bytes(8)
    p=tmp_path/'bad.gz'
    p.write_bytes(raw)
    with pytest.raises(ValueError): verify_file(p,hashlib.sha256(raw).hexdigest())
