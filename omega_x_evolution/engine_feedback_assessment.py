"""Read-only cross-plan feedback through current fenced DGM journals.

Reports are research advice, not a promotion or a live authorization. Each
journal is revalidated before and after evaluation, not globally locked.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from typing import TYPE_CHECKING

from .engine_feedback import Advice, PlanEvidence, RoundEvidence, SelectorIR, advise, _int

if TYPE_CHECKING:
    from .engine_experience import ExperienceJournal
    from .engine_memory import Selector
    from .ontos_managed_journal import Fence


def _hash(domain, value):
    return sha256(domain + b'\x00' + json.dumps(value, sort_keys=True,
                  separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')).hexdigest()


def scope_digest(config, population, memory_contract, source_fence):
    config = dict(config)
    del config['seed']
    return _hash(b'OMEGA-X/feedback-scope/v1', [config, population, memory_contract, source_fence])


def target_rounds_disjoint(target, sources):
    known = {r.digest for r in target.rows}
    if any(r.digest in known for p in sources for r in p.rows):
        raise ValueError('source round duplicates target evidence')


def assessment_seeds(seeds, schedules):
    if (type(seeds) is not tuple or len(seeds) != 2
            or not all(_int(s, 0, 2**32-1) for s in seeds)
            or seeds[0] == seeds[1] or any(set(seeds).intersection(s) for s in schedules)):
        raise ValueError('two fresh assessment seeds outside every plan required')
    return seeds


def assessment_digest(advice, binding, seeds, incumbent, before, after, eligible):
    return _hash(b'OMEGA-X/feedback-assessment/v1', [advice.evidence_sha256, advice.selector,
                 advice.supporting_plans, [advice.score.numerator, advice.score.denominator],
                 binding, seeds, incumbent, before, after, eligible, False])


@dataclass(frozen=True, slots=True)
class PlanRef:
    experience: ExperienceJournal
    retained: Fence
    dgm_fence: Fence
    source_fence: Fence


@dataclass(frozen=True, slots=True)
class Preview:
    advice: Advice
    incumbent: SelectorIR
    binding: str
    schedules: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class Assessment:
    preview: Preview
    seeds: tuple[int, int]
    before: tuple[tuple, ...]
    after: tuple[tuple, ...]
    eligible_for_review: bool
    digest: str

    @property
    def release_authorized(self) -> bool:
        return False


def _fence(f):
    return [f.generation, f.cursor.sequence, f.cursor.digest.hex(), f.lineage.hex()]


def _read(ref, *, complete):
    from .engine_experience import ExperienceJournal
    from .ontos_managed_journal import Fence
    if (type(ref) is not PlanRef or type(ref.experience) is not ExperienceJournal
            or any(type(f) is not Fence for f in (ref.retained, ref.dgm_fence, ref.source_fence))):
        raise ValueError('typed journal and three independent fences required')
    x = ref.experience
    d = x.dgm
    view = x.view(ref.retained, ref.dgm_fence, source_fence=ref.source_fence)
    if view.pending or (complete and view.imported != d.plan.rounds):
        raise ValueError('synchronized complete source campaign required')
    scope = scope_digest(asdict(d.plan.config), d.plan.population, d.memory.contract(),
                         _fence(ref.source_fence))
    schedule = tuple(s for i in range(d.plan.rounds) for s in d.plan.schedule(i))
    rows = tuple(RoundEvidence(e.round, e.digest, tuple(e.selector.wire()), e.label)
                 for e in view.entries)
    binding = [d.pin, x.pin, _fence(ref.retained), _fence(ref.dgm_fence),
               _fence(ref.source_fence), view.imported, view.invalidated_from]
    return PlanEvidence(d.pin, scope, schedule, rows), tuple(view.trusted_active.wire()), binding


def preview(target: PlanRef, sources: tuple[PlanRef, ...], candidates: tuple[Selector, ...]) -> Preview:
    from .engine_memory import Selector
    if (type(sources) is not tuple or len(sources) > 8 or type(candidates) is not tuple
            or not 1 <= len(candidates) <= 8 or any(type(c) is not Selector for c in candidates)):
        raise ValueError('feedback input budget')
    base, incumbent, binding = _read(target, complete=False)
    items = sorted((_read(s, complete=True) for s in sources), key=lambda x: x[0].plan)
    evidence = tuple(x[0] for x in items)
    target_rounds_disjoint(base, evidence)
    result = advise(base.scope, base.plan, base.seeds, evidence, incumbent,
                    tuple(tuple(c.wire()) for c in candidates))
    commitment = _hash(b'OMEGA-X/feedback-fences/v1', [binding, [x[2] for x in items]])
    return Preview(result, incumbent, commitment, (base.seeds, *(p.seeds for p in evidence)))


async def assess(target: PlanRef, sources: tuple[PlanRef, ...],
                 candidates: tuple[Selector, ...], seeds: tuple[int, int]) -> Assessment:
    from .engine import run
    from .engine_dgm import Selector, _metric, _promote, _valid_metrics
    from .ontos_epoch_journal_core import IntegrityError
    initial = preview(target, sources, candidates)
    assessment_seeds(seeds, initial.schedules)
    dgm = target.experience.dgm

    def guard():
        if preview(target, sources, candidates) != initial:
            raise IntegrityError('feedback evidence changed')

    async def measure(selector):
        rows = []
        for seed in seeds:
            guard()
            report = await run(replace(dgm.plan.config, seed=seed),
                               replace(dgm.memory, selector=Selector(*selector)),
                               source_fence=target.source_fence)
            rows.append(_metric(report))
            guard()
        if not _valid_metrics(rows, dgm.plan.config.budget):
            raise IntegrityError('invalid feedback assessment metrics')
        return tuple(tuple(r) for r in rows)

    before = await measure(initial.incumbent)
    after = before if initial.advice.selector == initial.incumbent else await measure(initial.advice.selector)
    eligible = initial.advice.selector != initial.incumbent and _promote(before, after)
    guard()
    digest = assessment_digest(initial.advice, initial.binding, seeds, initial.incumbent,
                               before, after, eligible)
    return Assessment(initial, seeds, before, after, eligible, digest)
