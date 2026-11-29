"""Bounded FeRAM 4-byte row wear model with copy-on-write and real shield.

Trusted supervisor supplies telemetry and virtual time. No physical I/O,
nonvolatile persistence, tenant boundary or erasure claim. Both read and
write consume one row cycle; exhausted rows are never accessed again.
"""
from dataclasses import dataclass
from threading import Lock
from .apex_shield import Limits, Telemetry, FeRAM, decide


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int
    now_ms: int
    mapping: tuple[int | None, ...]
    wear: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Result:
    allowed: bool
    reason: str
    value: int | None = None


class WearStore:
    def __init__(self, limits: Limits, logical: int, physical: int, endurance: int):
        if (type(limits) is not Limits or not _int(physical,2,4096)
                or not _int(logical,1,physical-1) or not _int(endurance,1,10**15)):
            raise ValueError('invalid geometry or endurance')
        self._limits = limits
        self._endurance = endurance
        self._state = Snapshot(0,0,(None,)*logical,(0,)*physical)
        self._values = [0]*physical
        self._lock = Lock()

    @property
    def snapshot(self):
        with self._lock:
            return self._state

    def _valid(self, revision, row, now):
        s = self._state
        return (_int(revision,0,2**63-2) and revision==s.revision
                and _int(row,0,len(s.mapping)-1) and _int(now,s.now_ms,2**63-1))

    def _commit(self, row, physical, now, value, *, writing):
        s = self._state
        wear = list(s.wear)
        wear[physical] += 1
        mapping = list(s.mapping)
        if writing:
            mapping[row] = physical
        next_state = Snapshot(s.revision+1,now,tuple(mapping),tuple(wear))
        if writing:
            self._values[physical] = value
        self._state = next_state
        return Result(True,'committed',value if not writing else None)

    def write(self, revision, row, value, telemetry: Telemetry, *, now, mode='qpi', deselect_ns=80):
        with self._lock:
            if not self._valid(revision,row,now) or not _int(value,0,2**32-1):
                return Result(False,'invalid revision, time, row or value')
            s = self._state
            live = set(s.mapping)
            candidates = ((w,p) for p,w in enumerate(s.wear) if p not in live and w<self._endurance)
            best = min(candidates,default=None)
            if best is None:
                return Result(False,'no non-exhausted spare row')
            _,p = best
            verdict = decide(self._limits,telemetry,FeRAM('write',mode,deselect_ns,p*4,4),now=now)
            if not verdict.allowed:
                return Result(False,verdict.reason)
            return self._commit(row,p,now,value,writing=True)

    def read(self, revision, row, telemetry: Telemetry, *, now, mode='qpi', deselect_ns=80):
        with self._lock:
            if not self._valid(revision,row,now):
                return Result(False,'invalid revision, time or row')
            s = self._state
            p = s.mapping[row]
            if p is None or s.wear[p]>=self._endurance:
                return Result(False,'unmapped or exhausted row')
            verdict = decide(self._limits,telemetry,FeRAM('read',mode,deselect_ns,p*4,4),now=now)
            if not verdict.allowed:
                return Result(False,verdict.reason)
            return self._commit(row,p,now,self._values[p],writing=False)
