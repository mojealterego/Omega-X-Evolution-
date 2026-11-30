import random
from dataclasses import replace
import numpy as np
import pytest
from omega_x_evolution.discovery import fixture
from omega_x_evolution.external_benchmark import METHODS, compare, _shinka_run


def test_real_selector_comparison_is_paired_and_replayable():
    args = dict(seeds=(81,82), tasks=('sum','ratio'), budget=72)
    before = random.getstate()
    np_before = np.random.get_state()
    report = compare(**args)
    assert report == compare(**args)
    assert random.getstate() == before
    np_after = np.random.get_state()
    assert np_before[0] == np_after[0] and np.array_equal(np_before[1], np_after[1]) and np_before[2:] == np_after[2:]
    assert len(report['runs']) == 20
    assert report['external_systems_compared'] == []
    assert report['external_components'][0]['name'] == 'ShinkaEvolve island sampler'
    for task in args['tasks']:
        for seed in args['seeds']:
            rows = [r for r in report['runs'] if r['task']==task and r['seed']==seed]
            assert {r['strategy'] for r in rows} == set(METHODS)
            assert len({r['dataset_sha256'] for r in rows}) == 1
            assert all(r['attempts']==72 and r['holdout_evaluations']==1 for r in rows)
            for r in rows:
                if r['strategy'].startswith('shinka-'):
                    assert r['selector_calls'] == 18
                    assert sum(r['island_counts']) == r['valid_candidates']
    assert all(sum(c[k] for k in ('wins','ties','losses','missing'))==4 for c in report['comparisons'])


@pytest.mark.parametrize('method', ['shinka-equal','shinka-weighted'])
def test_holdout_cannot_select_candidate(method):
    data=fixture('ratio',seed=83)
    changed=replace(data,holdout=tuple(replace(p,z=p.z+10) for p in data.holdout))
    a=_shinka_run(data,83,80,method)
    b=_shinka_run(changed,83,80,method)
    for key in ('expression','training_rmse','valid_candidates','island_counts','selector_calls'):
        assert a[key]==b[key]
    assert a['holdout_rmse']!=b['holdout_rmse']


@pytest.mark.parametrize('kwargs',[{'seeds':(1,1)},{'seeds':(True,)},{'tasks':('fake',)},
                                    {'budget':63},{'budget':513},{'budget':True}])
def test_invalid_protocol(kwargs):
    with pytest.raises(ValueError): compare(**kwargs)
