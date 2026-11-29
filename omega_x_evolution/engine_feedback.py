"""Deterministic cross-plan selector advice over independently verified evidence.

This pure reducer does not authenticate journals or execute candidates. Its
caller must supply current, source-fenced, revocation-filtered DGM experience
and reassess every recommendation on the target engine. No release authority.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
import json

SelectorIR = tuple[int, int, int]
_DOMAIN = b'OMEGA-X/cross-plan-feedback/v1\x00'


def _int(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def _pin(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def _selector(value):
    return (type(value) is tuple and len(value) == 3 and _int(value[0], 0, 3)
            and all(_int(x, 0, 16) for x in value[1:]))


def _seeds(value):
    return (type(value) is tuple and 4 <= len(value) <= 32 and len(value) % 4 == 0
            and all(_int(x, 0, 2**32-1) for x in value) and len(set(value)) == len(value))


@dataclass(frozen=True, slots=True)
class RoundEvidence:
    round: int
    digest: str
    selector: SelectorIR
    label: int


@dataclass(frozen=True, slots=True)
class PlanEvidence:
    plan: str
    scope: str
    seeds: tuple[int, ...]  # entire original schedule, including revoked rounds
    rows: tuple[RoundEvidence, ...]  # current non-revoked prefix only


@dataclass(frozen=True, slots=True)
class Advice:
    selector: SelectorIR
    supporting_plans: int
    score: Fraction
    evidence_sha256: str

    @property
    def release_authorized(self) -> bool:
        return False


def advise(scope: str, target_plan: str, target_seeds: tuple[int, ...],
           sources: tuple[PlanEvidence, ...], incumbent: SelectorIR,
           candidates: tuple[SelectorIR, ...]) -> Advice:
    """Equal-weight campaign means; require >=2 positive plans and no negative mean.

    A missing or neutral-only observation is not positive evidence. Overlap of
    any scheduled seeds or round digests is rejected, including with target.
    Returns the incumbent if evidence does not support a different candidate.
    Evidence commitments are integrity identifiers, not signatures or proof of
    independent randomness; callers must independently authenticate all inputs.
    """
    if (not _pin(scope) or not _pin(target_plan) or not _seeds(target_seeds)
            or type(sources) is not tuple or len(sources) > 8
            or not _selector(incumbent) or type(candidates) is not tuple
            or not 1 <= len(candidates) <= 8 or not all(_selector(c) for c in candidates)
            or len(set(candidates)) != len(candidates) or incumbent not in candidates):
        raise ValueError('feedback scope or budget')
    plans, seeds, digests = {target_plan}, set(target_seeds), set()
    for source in sources:
        if (type(source) is not PlanEvidence or source.scope != scope or not _pin(source.plan)
                or source.plan in plans or not _seeds(source.seeds) or seeds.intersection(source.seeds)
                or type(source.rows) is not tuple or len(source.rows) > len(source.seeds)//4):
            raise ValueError('incompatible or overlapping plan')
        plans.add(source.plan)
        seeds.update(source.seeds)
        for i, row in enumerate(source.rows, 1):
            if (type(row) is not RoundEvidence or not _int(row.round, i, i) or not _pin(row.digest)
                    or row.digest in digests or not _selector(row.selector) or not _int(row.label, -1, 1)):
                raise ValueError('invalid round evidence')
            digests.add(row.digest)
    wire = [scope, target_plan, list(target_seeds), list(incumbent), sorted(candidates),
            [[p.plan, list(p.seeds), [[r.round, r.digest, list(r.selector), r.label] for r in p.rows]]
             for p in sorted(sources, key=lambda p: p.plan)]]
    digest = sha256(_DOMAIN+json.dumps(wire, separators=(',', ':'), ensure_ascii=True).encode('ascii')).hexdigest()
    ranked = []
    for c in candidates:
        if c == incumbent:
            continue
        means = []
        for p in sources:
            labels = [r.label for r in p.rows if r.selector == c and r.label != 0]
            if labels:
                means.append(Fraction(sum(labels), len(labels)))
        support = sum(m > 0 for m in means)
        if support >= 2 and all(m >= 0 for m in means):
            ranked.append((sum(means)/len(means), support, c))
    if not ranked:
        return Advice(incumbent, 0, Fraction(0), digest)
    score, support, selected = min(ranked, key=lambda x: (-x[0], -x[1], x[2]))
    return Advice(selected, support, score, digest)
