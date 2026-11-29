from dataclasses import replace
from fractions import Fraction
import pytest
from omega_x_evolution.engine_feedback import Advice
from omega_x_evolution.engine_feedback_assessment import assessment_seeds, assessment_digest

A = Advice((0, 0, 0), 2, Fraction(1), 'a'*64)
S = ((1, 2, 3, 4), (5, 6, 7, 8))


def test_seed_disjoint_from_all_scheduled_rounds():
    assert assessment_seeds((9, 10), S) == (9, 10)
    for seed in range(1, 9):
        with pytest.raises(ValueError):
            assessment_seeds((seed, 10), S)


@pytest.mark.parametrize('seeds', [(9, 9), (True, 10), (-1, 10), (2**32, 10), [9, 10], (9,), (9, 10, 11)])
def test_seed_shape(seeds):
    with pytest.raises(ValueError):
        assessment_seeds(seeds, S)


def test_report_commitment_binds_every_input():
    before = ((0.1, 0.2, 2, 0, 'b'*64),)*2
    after = ((0.2, 0.2, 2, 0, 'c'*64),)*2
    args = (A, 'd'*64, (9, 10), (1, 0, 0), before, after, True)
    digest = assessment_digest(*args)
    assert len(digest) == 64
    assert digest == assessment_digest(*args)
    for i, value in enumerate((replace(A, score=Fraction(1, 2)), 'e'*64,
                                (10, 9), (1, 1, 0), after, before, False)):
        changed = list(args); changed[i] = value
        assert assessment_digest(*changed) != digest


def test_scope_excludes_only_seed_and_binds_population():
    from omega_x_evolution.engine_feedback_assessment import scope_digest
    cfg = {'seed': 1, 'budget': 20, 'generations': 1}
    contract = {'input': 'a'*64, 'runtime': 'b'*64, 'selector': [1, 0, 0]}
    fence = [0, 1, 'c'*64, 'd'*64]
    baseline = scope_digest(cfg, 5, contract, fence)
    assert baseline == scope_digest(dict(cfg, seed=99), 5, contract, fence)
    assert baseline != scope_digest(dict(cfg, budget=21), 5, contract, fence)
    assert baseline != scope_digest(cfg, 6, contract, fence)
    assert baseline != scope_digest(cfg, 5, dict(contract, input='f'*64), fence)
    assert baseline != scope_digest(cfg, 5, contract, [0, 2, 'c'*64, 'd'*64])
    assert cfg['seed'] == 1


def test_target_round_digest_collision_rejected():
    from omega_x_evolution.engine_feedback import PlanEvidence, RoundEvidence
    from omega_x_evolution.engine_feedback_assessment import target_rounds_disjoint
    row = RoundEvidence(1, 'a'*64, (0, 0, 0), 1)
    target = PlanEvidence('b'*64, 'c'*64, (1, 2, 3, 4), (row,))
    source = PlanEvidence('d'*64, 'c'*64, (5, 6, 7, 8), (row,))
    with pytest.raises(ValueError):
        target_rounds_disjoint(target, (source,))
    target_rounds_disjoint(target, (replace(source, rows=(replace(row, digest='e'*64),)),))
