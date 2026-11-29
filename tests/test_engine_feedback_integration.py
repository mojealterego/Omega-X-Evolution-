import asyncio
from dataclasses import replace

import pytest
from omega_x_evolution.engine import run
from omega_x_evolution.engine_dgm import BASE, DGMJournal, Selector, _metric, _promote
from omega_x_evolution.engine_experience import ExperienceJournal, revoke_bytes
from omega_x_evolution.engine_feedback_assessment import PlanRef, assess, preview
from omega_x_evolution.ontos_epoch_journal_core import IntegrityError
from test_engine_experience import setup
from test_ontos_otce import R

C = Selector(0, 0, 0)
POOL = (BASE, C)
SEEDS = (100, 200)


def target(tmp):
    _, _, f, _, d, h, x, z, _, _ = setup(tmp, seed=555)
    return PlanRef(x, z, h, f.fence), d


def source(tmp, t, seed, *, synchronize=True, changed_config=False):
    d0 = t.experience.dgm
    plan = replace(d0.plan, rounds=1, seed=seed)
    if changed_config:
        plan = replace(plan, config=replace(plan.config, budget=21))
    a, b, c, e = (tmp/f'{seed}-{suffix}' for suffix in ('da', 'ds', 'ea', 'es'))
    for path in (a, b, c, e):
        path.mkdir(mode=0o700)
    d = DGMJournal(a/'floor.db', b, d0.memory, plan, plan.pin(d0.memory))
    h = d.initialize(source_fence=t.source_fence)
    x = ExperienceJournal(c/'floor.db', e, d, ExperienceJournal.pin_for(d))
    z = x.initialize(h, source_fence=t.source_fence)
    g = asyncio.run(d.step(h, source_fence=t.source_fence))
    assert g.status == 'COMMITTED'
    if synchronize:
        update = x.sync(z, g.fence, source_fence=t.source_fence)
        assert update.status == 'COMMITTED'
        z = update.fence
    return PlanRef(x, z, g.fence, t.source_fence)


def revoke(ref):
    x = ref.experience
    view = x.view(ref.retained, ref.dgm_fence, source_fence=ref.source_fence)
    reason = 'a'*64
    sig = R.sign(revoke_bytes(x.pin, 1, view.entries[0].digest, reason))
    update = x.revoke(ref.retained, ref.dgm_fence, 1, reason, sig, source_fence=ref.source_fence)
    assert update.status == 'COMMITTED'
    return replace(ref, retained=update.fence)


def test_real_engine_assessment_and_no_automatic_promotion(tmp_path):
    t, d = target(tmp_path)
    s = source(tmp_path, t, 41)
    assert s.experience.view(s.retained, s.dgm_fence, source_fence=s.source_fence).entries[0].label == 1
    p = preview(t, (s,), POOL)
    assert p.advice.selector == tuple(BASE.wire())
    result = asyncio.run(assess(t, (s,), POOL, SEEDS))
    expected = tuple(tuple(_metric(asyncio.run(run(replace(d.plan.config, seed=seed), d.memory,
                                                     source_fence=t.source_fence)))) for seed in SEEDS)
    assert result.before == result.after == expected
    assert not result.eligible_for_review and not result.release_authorized
    assert preview(t, (s,), POOL) == p


def test_real_two_plan_feedback_and_revocation(tmp_path):
    t, _ = target(tmp_path)
    a, b = source(tmp_path, t, 41), source(tmp_path, t, 42)
    vb = b.experience.view(b.retained, b.dgm_fence, source_fence=b.source_fence)
    expected = C if vb.entries[0].label == 1 and vb.entries[0].selector == C else BASE
    p = preview(t, (a, b), POOL)
    assert p == preview(t, (b, a), POOL)
    assert p.advice.selector == tuple(expected.wire())
    out = asyncio.run(assess(t, (a, b), POOL, SEEDS))
    assert out.eligible_for_review == (expected != BASE and _promote(out.before, out.after))
    assert not out.release_authorized
    new = revoke(a)
    with pytest.raises(IntegrityError):
        preview(t, (a, b), POOL)
    fresh = preview(t, (new, b), POOL)
    assert fresh.binding != p.binding
    assert fresh.advice.selector == tuple(BASE.wire())


def test_pending_and_incompatible_source_rejected(tmp_path):
    t, _ = target(tmp_path)
    pending = source(tmp_path, t, 41, synchronize=False)
    with pytest.raises(ValueError):
        preview(t, (pending,), POOL)
    changed = source(tmp_path, t, 42, changed_config=True)
    with pytest.raises(ValueError):
        preview(t, (changed,), POOL)


def test_revocation_during_actual_evaluation(tmp_path, monkeypatch):
    import omega_x_evolution.engine as engine
    t, _ = target(tmp_path)
    s = source(tmp_path, t, 41)
    real = engine.run

    async def interrupt(*args, **kwargs):
        report = await real(*args, **kwargs)
        revoke(s)
        return report

    monkeypatch.setattr(engine, 'run', interrupt)
    with pytest.raises(IntegrityError):
        asyncio.run(assess(t, (s,), POOL, SEEDS))
