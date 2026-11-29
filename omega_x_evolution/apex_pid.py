"""Bounded per-event discrete thermal PID for advisory model scheduling.

Gains are thousandths of ms per error unit. Integral and derivative are
per accepted-event sample, not wall-clock time. No hardware actuation.
"""
from dataclasses import dataclass


def _int(v, lo, hi):
    return type(v) is int and lo <= v <= hi


@dataclass(frozen=True, slots=True)
class Config:
    target_mc: int
    kp: int
    ki: int
    kd: int
    integral_limit: int
    min_delay: int
    max_delay: int

    def __post_init__(self):
        if (not _int(self.target_mc, -40000, 125000)
                or not all(_int(g, 0, 1000000) for g in (self.kp, self.ki, self.kd))
                or not _int(self.integral_limit, 0, 10**9)
                or not _int(self.min_delay, 0, 1000000)
                or not _int(self.max_delay, self.min_delay, 1000000)):
            raise ValueError('invalid PID configuration')


@dataclass(frozen=True, slots=True)
class State:
    integral: int = 0
    previous_error: int | None = None


def update(config: Config, state: State, temp_mc: int,
           delays: tuple[int, ...]) -> tuple[State, int]:
    """Conditional integration anti-windup, then conservative delay quantization."""
    if type(config) is not Config or type(state) is not State:
        raise ValueError('typed PID configuration and state required')
    config.__post_init__()
    c = config
    if (not _int(temp_mc, -40000, 125000)
            or not _int(state.integral, -c.integral_limit, c.integral_limit)
            or (state.previous_error is not None and not _int(state.previous_error, -165000, 165000))
            or type(delays) is not tuple or not 1 <= len(delays) <= 4
            or not all(_int(d, c.min_delay, c.max_delay) for d in delays)
            or len(set(delays)) != len(delays)):
        raise ValueError('invalid PID observation or delay grid')
    error = temp_mc-c.target_mc
    derivative = 0 if state.previous_error is None else error-state.previous_error
    integral = max(-c.integral_limit, min(c.integral_limit, state.integral+error))
    low, high = min(delays)*1000, max(delays)*1000

    def command(i):
        return c.kp*error+c.ki*i+c.kd*derivative

    raw = command(integral)
    if (raw > high and error > 0) or (raw < low and error < 0):
        integral = state.integral
    bounded = max(low, min(high, raw))
    delay = min(d for d in delays if d*1000 >= bounded)
    return State(integral, error), delay
