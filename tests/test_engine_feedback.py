from dataclasses import replace
from fractions import Fraction
import pytest
from omega_x_evolution.engine_feedback import PlanEvidence, RoundEvidence, advise

S='1'*64
BASE=(1,0,0)
C=(0,0,0)
D=(1,2,3)

def plan(i, labels=(1,), selector=C):
    return PlanEvidence(f'{i:064x}', S, tuple(range(i*32,i*32+4*len(labels))),
                        tuple(RoundEvidence(j+1, f'{i*100+j:064x}', selector, v)
                              for j,v in enumerate(labels)))

def run(*p, candidates=(BASE,C,D), target=1000):
    return advise(S, 'f'*64, (target,target+1,target+2,target+3), p, BASE, candidates)

def test_requires_two_independent_positive_plans():
    assert run(plan(2)).selector == BASE
    x=run(plan(2),plan(3))
    assert x.selector==C and x.supporting_plans==2 and x.score==1
    assert x.release_authorized is False

def test_negative_plan_vetoes_even_if_other_plan_has_many_positive_rounds():
    x=run(plan(2,(1,)*8),plan(3,(1,)),plan(4,(-1,)))
    assert x.selector==BASE

def test_equal_campaign_weight_and_neutral_label():
    x=run(plan(2,(1,1,1,-1,0)),plan(3,(1,)))
    assert x.selector==C and x.score==Fraction(3,4)

def test_determinism_permutation_and_tie():
    a,b,c,d=plan(2),plan(3),plan(4,selector=D),plan(5,selector=D)
    assert run(a,b,c,d)==run(d,b,a,c,candidates=(D,C,BASE))
    assert run(a,b,c,d).selector==min(C,D)

def test_empty_neutral_and_no_candidate():
    assert run().selector==BASE
    assert run(plan(2,(0,)),plan(3,(0,))).selector==BASE
    assert run(plan(2),plan(3),candidates=(BASE,D)).selector==BASE

@pytest.mark.parametrize('bad', [
    lambda p: replace(p, scope='2'*64),
    lambda p: replace(p, plan='f'*64),
    lambda p: replace(p, seeds=(1000,1001,1002,1003)),
    lambda p: replace(p, seeds=(1,1,2,3)),
    lambda p: replace(p, seeds=(True,1,2,3)),
    lambda p: replace(p, rows=(replace(p.rows[0], label=True),)),
    lambda p: replace(p, rows=(replace(p.rows[0], selector=(4,0,0)),)),
    lambda p: replace(p, rows=(replace(p.rows[0], round=2),)),
    lambda p: replace(p, rows=(replace(p.rows[0], digest='z'*64),)),
])
def test_invalid_evidence_rejected(bad):
    with pytest.raises(ValueError): run(bad(plan(2)))

def test_duplicate_plan_seed_and_record_rejected():
    a,b=plan(2),plan(3)
    for x,y in ((a,a),(a,replace(b,seeds=a.seeds)),
                (a,replace(b,rows=(replace(b.rows[0],digest=a.rows[0].digest),)))):
        with pytest.raises(ValueError): run(x,y)

def test_revocation_overlay_excludes_removed_suffix():
    a,b=plan(2,(1,1)),plan(3)
    assert run(a,b).selector==C
    assert run(replace(a,rows=()),b).selector==BASE

def test_no_baseline_and_duplicate_candidates_rejected():
    for candidates in ((C,D),(BASE,BASE)):
        with pytest.raises(ValueError): run(plan(2),candidates=candidates)

def test_scope_binding_and_evidence_commitment():
    a,b=plan(2),plan(3)
    x=run(a,b)
    assert x.evidence_sha256!=run(a,b,target=2000).evidence_sha256
    assert x.evidence_sha256!=run(a,replace(b,rows=())).evidence_sha256
    assert x.evidence_sha256!=run(a,b,candidates=(BASE,C)).evidence_sha256
