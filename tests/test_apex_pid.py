from dataclasses import replace
import pytest
from omega_x_evolution.apex_pid import Config, State, update
from omega_x_evolution.apex_mpc import run_mpc
from omega_x_evolution.apex_planner import Scenario, Plan, evaluate
from omega_x_evolution.apex_shield import Limits, MTJ, HTP
from omega_x_evolution.apex_twin import Parameters

L = Limits(100, 43000, 1024, 600000, 650000, 1000)
HOT = Scenario(L, Parameters(42850, 10, 100, 3, 2, 64))
COOL = Scenario(L, replace(HOT.parameters, ambient_mc=25000))
P = Config(42850, 1000, 100, 0, 100000, 0, 20)


def test_antiwindup_and_recovery():
    s = State()
    for _ in range(20):
        s, delay = update(P, s, 42900, (0, 10, 20))
        assert delay == 20 and s.integral == 0
    s, delay = update(P, s, 42840, (0, 10, 20))
    assert delay == 0 and s.integral == 0


def test_integral_and_derivative():
    c = Config(40000, 0, 1000, 0, 100, 0, 100)
    s, d = update(c, State(), 40010, (0, 10, 20, 100))
    assert s.integral == 10 and d == 10
    s, d = update(c, s, 40010, (0, 10, 20, 100))
    assert s.integral == 20 and d == 20
    c = replace(c, ki=0, kd=1000)
    s, d = update(c, State(), 40010, (0, 10, 20, 100))
    assert d == 0
    s, d = update(c, s, 40020, (0, 10, 20, 100))
    assert d == 10


def test_closed_loop_and_deterministic_replay():
    work = (MTJ('read', 100),)*3
    args = (work, (HOT, COOL), HOT, (0, 20), 60)
    out = run_mpc(*args, horizon=1, pid=P)
    assert out.status == 'COMPLETE'
    assert tuple(e.at_ms for e in out.events) == (0,20,40)
    assert out.final == evaluate(work, Plan('replay', out.events), HOT, 60).final
    assert out == run_mpc(*args, horizon=1, pid=P)


def test_unsafe_pid_falls_back_and_shield_stops():
    work = (MTJ('read', 100),)*2
    c = replace(P, kp=0, ki=0)
    out = run_mpc(work, (HOT,), HOT, (0,20), 40, horizon=1, pid=c)
    assert out.status == 'COMPLETE' and out.advice_rejections == 1
    out = run_mpc(work, (HOT,), HOT, (0,), 40, horizon=1, pid=c)
    assert out.status == 'STOP' and out.final.revision == 1
    out = run_mpc((HTP(1,1),), (HOT,), HOT, (0,20), 40, pid=P)
    assert out.status == 'STOP' and out.final.revision == 0


def test_mixed_advice_and_out_of_envelope_rejected():
    for kwargs in ({'pid': P, 'advisory': (0,)}, {'pid': replace(P,target_mc=43000)}, {'pid': object()}):
        with pytest.raises(ValueError):
            run_mpc((MTJ('read',100),), (HOT,), HOT, (0,20), 40, **kwargs)


@pytest.mark.parametrize('changes', [{'kp':True},{'ki':-1},{'target_mc':125001},{'integral_limit':-1},{'min_delay':21}])
def test_invalid_config(changes):
    with pytest.raises(ValueError): replace(P, **changes)


@pytest.mark.parametrize('state,temp,delays', [(State(),True,(0,20)),(State(),0,(0,0)),(State(),0,(21,)),(State(100001),0,(0,20))])
def test_invalid_step(state,temp,delays):
    with pytest.raises(ValueError): update(P,state,temp,delays)


def test_integral_only_saturation_still_requests_maximum_delay():
    c = Config(40000, 0, 1000, 0, 1000, 0, 20)
    s, d = update(c, State(), 40100, (0, 10, 20))
    assert s.integral == 0 and d == 20


def test_pid_veto_freezes_integral(monkeypatch):
    import omega_x_evolution.apex_mpc as mpc
    real = mpc.pid_update
    seen = []
    def observe(config, state, temp, delays):
        seen.append(state)
        return real(config, state, temp, delays)
    monkeypatch.setattr(mpc, 'pid_update', observe)
    c = Config(25000, 0, 0, 0, 100000, 0, 20)
    work = (MTJ('read',100),)*3
    out = run_mpc(work, (HOT,COOL), COOL, (0,20), 60, horizon=1, pid=c)
    assert out.status == 'COMPLETE' and out.advice_rejections == 2
    assert len(seen) == 4  # initial validation and three event samples
    assert seen[3].integral == seen[2].integral == 0
    assert seen[3].previous_error == 100
