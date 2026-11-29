"""Deterministic ReRAM refresh/remap model, not a physical driver.

The supervisor supplies time, telemetry and fault injection. Trusted in-memory
metadata is independent of the modeled corrupted codeword. No persistence,
physical read command, retention calibration or hardware safety claim.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
from threading import Lock
from .apex_ecc import Status, encode, decode
from .apex_shield import Limits, Telemetry, ReRAM, decide


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int
    now_ms: int
    mapping: tuple[int | None, ...]
    wear: tuple[int, ...]
    busy_until_ms: int = 0
    polled: bool = False


@dataclass(frozen=True, slots=True)
class Result:
    allowed: bool
    reason: str
    value: int | None = None
    needs_refresh: bool = False


@dataclass(frozen=True, slots=True)
class _Cell:
    code: int
    tag: bytes
    written_ms: int


def _tag(row, value):
    return sha256(b'OMEGA-X/ReRAM/model/v1\x00' + row.to_bytes(2, 'big') + value.to_bytes(8, 'big')).digest()


class Store:
    def __init__(self, limits: Limits, logical: int, physical: int, endurance: int,
                 busy_ms: int, refresh_ms: int):
        if (type(limits) is not Limits or not _int(physical, 2, 4096)
                or not _int(logical, 1, physical-1) or not _int(endurance, 1, 10**15)
                or not _int(busy_ms, 1, 60000) or not _int(refresh_ms, 1, 10**15)):
            raise ValueError('invalid ReRAM geometry or model parameters')
        self._limits, self._endurance = limits, endurance
        self._busy_ms, self._refresh_ms = busy_ms, refresh_ms
        self._state = Snapshot(0, 0, (None,)*logical, (0,)*physical)
        self._cells: tuple[_Cell | None, ...] = (None,)*physical
        self._lock = Lock()

    @property
    def snapshot(self):
        with self._lock:
            return self._state

    def _time(self, now):
        return _int(now, self._state.now_ms, 2**63-1-self._busy_ms)

    def _revision(self, revision, now):
        return (_int(revision, 0, 2**63-2) and revision == self._state.revision
                and self._time(now))

    def _row(self, row):
        return _int(row, 0, len(self._state.mapping)-1)

    def _telemetry(self, t, now):
        # Validate original telemetry before substituting the model WIP state.
        if not self._time(now) or not decide(self._limits, t, ReRAM('poll', 0), now=now).allowed:
            return None
        return replace(t, reram_busy=t.reram_busy or now < self._state.busy_until_ms,
                       reram_polled=self._state.polled)

    def poll(self, revision, telemetry: Telemetry, *, now):
        with self._lock:
            if not self._revision(revision, now):
                return Result(False, 'invalid revision or time')
            t = self._telemetry(telemetry, now)
            if t is None:
                return Result(False, 'unsafe telemetry')
            self._state = replace(self._state, revision=revision+1, now_ms=now, polled=not t.reram_busy)
            return Result(True, 'busy' if t.reram_busy else 'ready')

    def _inspect(self, row, now, t):
        # Diagnostic model access only; the base shield has no physical read opcode.
        if not self._row(row) or t is None or t.reram_busy or not t.reram_polled:
            return Result(False, 'unready or unsafe diagnostic access')
        p = self._state.mapping[row]
        if p is None or (cell := self._cells[p]) is None:
            return Result(False, 'unmapped row')
        out = decode(cell.code)
        if out.data is None or _tag(row, out.data) != cell.tag:
            return Result(False, 'integrity failure')
        return Result(True, 'verified', out.data,
                      out.status is Status.CORRECTED or now-cell.written_ms >= self._refresh_ms)

    def read(self, row, telemetry: Telemetry, *, now):
        with self._lock:
            return self._inspect(row, now, self._telemetry(telemetry, now))

    def _write(self, row, value, now, t):
        if t is None or not decide(self._limits, t, ReRAM('write', 9), now=now).allowed:
            return Result(False, 'shield denied write')
        s = self._state
        live = set(s.mapping)
        best = min(((w, p) for p,w in enumerate(s.wear)
                    if p not in live and w < self._endurance), default=None)
        if best is None:
            return Result(False, 'no non-exhausted spare')
        _, p = best
        cells, mapping, wear = list(self._cells), list(s.mapping), list(s.wear)
        cells[p] = _Cell(encode(value), _tag(row, value), now)
        mapping[row], wear[p] = p, wear[p]+1
        next_state = Snapshot(s.revision+1, now, tuple(mapping), tuple(wear), now+self._busy_ms, False)
        self._cells, self._state = tuple(cells), next_state
        return Result(True, 'remapped')

    def write(self, revision, row, value, telemetry: Telemetry, *, now):
        with self._lock:
            if not self._revision(revision, now) or not self._row(row) or not _int(value, 0, 2**64-1):
                return Result(False, 'invalid write request')
            return self._write(row, value, now, self._telemetry(telemetry, now))

    def refresh(self, revision, row, telemetry: Telemetry, *, now):
        with self._lock:
            if not self._revision(revision, now):
                return Result(False, 'invalid revision or time')
            t = self._telemetry(telemetry, now)
            result = self._inspect(row, now, t)
            if not result.allowed or not result.needs_refresh:
                return Result(False, 'no verified refresh candidate')
            return self._write(row, result.value, now, t)

    def inject_fault(self, revision, row, mask, *, now):
        """Explicit trusted testbed operation; flips only the modeled codeword."""
        with self._lock:
            if (not self._revision(revision, now) or not self._row(row)
                    or not _int(mask, 1, 2**72-1)):
                return Result(False, 'invalid fault injection')
            p = self._state.mapping[row]
            if p is None or (cell := self._cells[p]) is None:
                return Result(False, 'unmapped row')
            cells = list(self._cells)
            cells[p] = replace(cell, code=cell.code ^ mask)
            next_state = replace(self._state, revision=revision+1, now_ms=now)
            self._cells, self._state = tuple(cells), next_state
            return Result(True, 'fault injected')
