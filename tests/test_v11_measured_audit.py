import copy
import gzip
import hashlib
import json
from pathlib import Path

import pytest
from omega_x_evolution.v11_measured_audit import audit_file, audit_payload

EVIDENCE = Path(__file__).resolve().parents[1] / 'docs/omega/evidence'
CASES = (
    ('v11-native-20261201', '878c43df9d9d8b2bb98cb11cca4dbc4a3fc296181b3e2156538e8cb722260b91', 18, 36, 4995648),
    ('v11-dgm-outer-20261201', '9e1c1af36642ef54f86a29de33c1cebf73aa9b9982d597746eedb345fac59338', 12, 24, 1699908),
    ('v11-alphaevolve-20261201', '52381172b2cdb69ad875fa2df4b8bbc62edbf2cf1194a8282e8ee6398509060e', 18, 36, 2549862),
)


@pytest.mark.parametrize('folder,pin,records,runs,nodes', CASES)
def test_actual_historical_report(folder,pin,records,runs,nodes):
    a = audit_file(EVIDENCE/folder/'report.json.gz', pin)
    assert a['verified_winners'] == records
    assert a['historical_runs'] == runs
    assert a['historical_train_nodes'] == nodes
    assert a['recomputed_observations'] == (records//2)*(117+435)
    assert a['trajectory_replayed'] is False
    assert a['release_authorized'] is False


@pytest.fixture(scope='module')
def report():
    return json.loads(gzip.decompress((EVIDENCE/CASES[1][0]/'report.json.gz').read_bytes()))


@pytest.mark.parametrize('kind',['rmse','accuracy','genome','expression','budget','manifest','holdout','timing','missing','duplicate','release','trace','seed','boolean','upstream'])
def test_forgery_rejected(report,kind):
    d=copy.deepcopy(report)
    p=d['pairs'][0]; r=p['results']['dgm-outer-sim']
    if kind=='rmse': r['holdout_rmse']+=0.01
    elif kind=='accuracy': r['training_accuracy']=0.99
    elif kind=='genome': r['genome'][0]=True
    elif kind=='expression': r['expression']='x'
    elif kind=='budget': r['train_nodes']+=1
    elif kind=='manifest': d['manifest'][0]['train_sha256']='f'*64
    elif kind=='holdout': r['holdout_calls']-=1
    elif kind=='timing': p['timings'][0]['method']='dgm-outer-sim'
    elif kind=='missing': d['pairs'].pop()
    elif kind=='duplicate': d['pairs'][1]=copy.deepcopy(p)
    elif kind=='release': r['release_authorized']=True
    elif kind=='trace': r['trace_sha256']='not-a-hash'
    elif kind=='seed': r['seed']+=1
    elif kind=='boolean': r['rejected']=False
    elif kind=='upstream': d['upstream_commit']='0'*40
    with pytest.raises(ValueError): audit_payload(d)


def test_pinned_input_and_limits(tmp_path):
    p=tmp_path/'e.gz'
    for raw in (b'{"schema":1,"schema":2}', b'{"x":NaN}', b' '*(4*1024*1024+1)):
        data=gzip.compress(raw,mtime=0);p.write_bytes(data)
        with pytest.raises(ValueError): audit_file(p,hashlib.sha256(data).hexdigest())
    with pytest.raises(ValueError): audit_file(p,'0'*64)
    with pytest.raises(ValueError): audit_file(p,'invalid')
