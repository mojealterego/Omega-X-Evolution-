"""Bounded integer event-driven SNN reference, not a Loihi device adapter.

Signed input events, INT8 weights/reward, signed INT24 membrane and traces,
linear virtual-time decay and reward-modulated local pre/post coincidence.
No trained weights, QAT, hardware timing, energy or physical actuation.
"""
from dataclasses import dataclass
from threading import Lock

_LO, _HI = -(1 << 23), (1 << 23)-1


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def _clip(v, lo, hi):
    return max(lo, min(hi, v))


def _decay(v, amount):
    return max(0, v-amount) if v >= 0 else min(0, v+amount)


class DeltaEncoder:
    """INT16 reconstruction, one signed threshold event per channel per sample."""
    def __init__(self, channels: int, threshold: int):
        if not _int(channels, 1, 32) or not _int(threshold, 1, 32767):
            raise ValueError('invalid encoder shape or threshold')
        self._threshold = threshold
        self._reconstruction = (0,)*channels
        self._lock = Lock()

    @property
    def reconstruction(self):
        with self._lock:
            return self._reconstruction

    def step(self, sample: tuple[int, ...]):
        with self._lock:
            old = self._reconstruction
            if (type(sample) is not tuple or len(sample) != len(old)
                    or not all(_int(v, -32768, 32767) for v in sample)):
                raise ValueError('invalid INT16 sample')
            t = self._threshold
            events = tuple((i, 1 if x-y >= t else -1) for i,(x,y) in enumerate(zip(sample,old))
                           if abs(x-y) >= t)
            values = list(old)
            for i, sign in events:
                values[i] += sign*t
            self._reconstruction = tuple(values)
            return events


@dataclass(frozen=True, slots=True)
class Config:
    threshold: int
    membrane_leak: int
    trace_increment: int
    trace_leak: int
    trace_max: int
    max_update: int

    def __post_init__(self):
        if (not _int(self.threshold, 1, _HI) or not _int(self.membrane_leak, 0, _HI)
                or not _int(self.trace_increment, 1, _HI) or not _int(self.trace_leak, 0, _HI)
                or not _int(self.trace_max, 1, _HI) or self.trace_increment > self.trace_max
                or not _int(self.max_update, 1, 127)):
            raise ValueError('invalid SNN parameters')


@dataclass(frozen=True, slots=True)
class Snapshot:
    revision: int
    now: int
    membrane: tuple[int, ...]
    pre: tuple[int, ...]
    post: tuple[int, ...]
    weights: tuple[tuple[int, ...], ...]


@dataclass(frozen=True, slots=True)
class Step:
    spikes: tuple[int, ...]
    synaptic_ops: int  # inference MAC contributions only
    plasticity_pairs: int  # pairs considered, not total instruction count


class Network:
    """Single-session CAS transitions; one spike maximum per neuron per step."""
    def __init__(self, config: Config, weights: tuple[tuple[int, ...], ...]):
        if (type(config) is not Config or type(weights) is not tuple or not 1 <= len(weights) <= 16
                or type(weights[0]) is not tuple or not 1 <= len(weights[0]) <= 32
                or not all(type(row) is tuple and len(row)==len(weights[0])
                           and all(_int(w,-128,127) for w in row) for row in weights)):
            raise ValueError('invalid INT8 topology')
        config.__post_init__()
        self._config = config
        self._state = Snapshot(0,0,(0,)*len(weights),(0,)*len(weights[0]),(0,)*len(weights),weights)
        self._lock = Lock()

    @property
    def snapshot(self):
        with self._lock:
            return self._state

    def step(self, revision: int, now: int, events: tuple[tuple[int,int], ...], reward: int) -> Step:
        with self._lock:
            s, c = self._state, self._config
            if (not _int(revision,0,2**63-2) or revision!=s.revision
                    or not _int(now,s.now+1,min(s.now+1000000,2**63-1))
                    or not _int(reward,-128,127) or type(events) is not tuple
                    or len(events)>len(s.pre)):
                raise ValueError('invalid SNN transition')
            last = -1
            for event in events:
                if (type(event) is not tuple or len(event)!=2
                        or not _int(event[0],last+1,len(s.pre)-1)
                        or type(event[1]) is not int or event[1] not in (-1,1)):
                    raise ValueError('invalid sparse event order or sign')
                last = event[0]
            dt = now-s.now
            pre = [_decay(v,c.trace_leak*dt) for v in s.pre]
            post = [_decay(v,c.trace_leak*dt) for v in s.post]
            signs = dict(events)
            for i, sign in events:
                pre[i] = _clip(pre[i]+sign*c.trace_increment,-c.trace_max,c.trace_max)
            membrane = [_clip(_decay(v,c.membrane_leak*dt)+sum(row[i]*sign for i,sign in events),_LO,_HI)
                        for v,row in zip(s.membrane,s.weights)]
            spikes = tuple(j for j,v in enumerate(membrane) if v>=c.threshold)
            fired = set(spikes)
            for j in spikes:
                membrane[j] -= c.threshold
            # Three-factor local rule: pre/post coincidence modulated by signed reward.
            # Prior post trace avoids counting current post spike twice.
            weights = s.weights
            pairs = 0
            if reward:
                weights = tuple(tuple(_clip(w+_clip(reward*(pre[i]*(j in fired)-post[j]*signs.get(i,0)),
                                                   -c.max_update,c.max_update),-128,127)
                                      for i,w in enumerate(row)) for j,row in enumerate(s.weights))
                pairs = len(s.pre)*len(s.post)
            for j in spikes:
                post[j] = min(c.trace_max,post[j]+c.trace_increment)
            self._state = Snapshot(revision+1,now,tuple(membrane),tuple(pre),tuple(post),weights)
            return Step(spikes,len(events)*len(s.post),pairs)
