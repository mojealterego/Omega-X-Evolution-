from dataclasses import replace
from concurrent.futures import ThreadPoolExecutor
import pytest
from omega_x_evolution.apex_shield import Limits, Telemetry
from omega_x_evolution.apex_reram import Store

L = Limits(100, 43000, 1024, 600000, 650000, 1000)
T = Telemetry(0, 25000, 0, False, False, False)


def poll(s, now):
    return s.poll(s.snapshot.revision, replace(T, observed_ms=now), now=now)


def write(s, row, data, now):
    return s.write(s.snapshot.revision, row, data, replace(T, observed_ms=now), now=now)


def read(s, row, now):
    return s.read(row, replace(T, observed_ms=now), now=now)


def refresh(s, row, now):
    return s.refresh(s.snapshot.revision, row, replace(T, observed_ms=now), now=now)


def stored():
    s = Store(L, 1, 3, 3, 2, 10)
    assert poll(s, 0).allowed and write(s, 0, 123, 0).allowed
    assert poll(s, 2).allowed
    return s


def test_wip_and_new_poll_required():
    s = Store(L, 1, 3, 3, 2, 10)
    assert not write(s, 0, 1, 0).allowed
    assert poll(s, 0).allowed and write(s, 0, 1, 0).allowed
    assert not read(s, 0, 1).allowed
    assert poll(s, 1).allowed
    assert not write(s, 0, 2, 2).allowed
    assert not read(s, 0, 2).allowed
    assert poll(s, 2).allowed and read(s, 0, 2).value == 1
    assert write(s, 0, 2, 2).allowed


def test_age_refresh_and_remap():
    s = stored()
    assert not refresh(s, 0, 9).allowed
    assert read(s, 0, 10).needs_refresh
    assert refresh(s, 0, 10).allowed
    assert s.snapshot.mapping == (1,) and s.snapshot.wear == (1, 1, 0)
    assert not read(s, 0, 11).allowed
    assert poll(s, 12).allowed
    assert read(s, 0, 12).value == 123
    assert not read(s, 0, 12).needs_refresh


def test_single_error_corrects_and_refreshes():
    s = stored()
    assert s.inject_fault(s.snapshot.revision, 0, 1 << 8, now=2).allowed
    result = read(s, 0, 2)
    assert result.allowed and result.value == 123 and result.needs_refresh
    assert refresh(s, 0, 2).allowed and poll(s, 4).allowed
    assert read(s, 0, 4).value == 123 and not read(s, 0, 4).needs_refresh


@pytest.mark.parametrize('mask', [3, 7])
def test_detected_damage_denies_data_and_remap(mask):
    s = stored()
    assert s.inject_fault(s.snapshot.revision, 0, mask, now=2).allowed
    before = s.snapshot
    assert not read(s, 0, 2).allowed and read(s, 0, 2).value is None
    assert not refresh(s, 0, 2).allowed and s.snapshot == before


def test_wear_exhaustion_and_atomic_denial():
    s = Store(L, 1, 2, 1, 2, 2)
    assert poll(s, 0).allowed and write(s, 0, 42, 0).allowed
    assert poll(s, 2).allowed and refresh(s, 0, 2).allowed
    assert poll(s, 4).allowed
    before = s.snapshot
    assert not refresh(s, 0, 4).allowed and s.snapshot == before
    assert read(s, 0, 4).value == 42


def test_stale_hot_and_inconsistent_telemetry():
    s = stored()
    before = s.snapshot
    for t, now in [(T, 101), (replace(T, observed_ms=2, temp_mc=43000), 2),
                   (replace(T, observed_ms=2, reram_busy=True), 2)]:
        assert not s.write(before.revision, 0, 9, t, now=now).allowed
        assert s.snapshot == before
    assert not s.write(True, 0, 9, T, now=2).allowed
    assert not s.poll(before.revision, T, now=1).allowed
    assert s.snapshot == before


def test_concurrent_write_one_revision():
    s = stored()
    rev = s.snapshot.revision
    t = replace(T, observed_ms=2)
    with ThreadPoolExecutor(8) as p:
        out = list(p.map(lambda v: s.write(rev, 0, v, t, now=2), range(32)))
    assert sum(v.allowed for v in out) == 1
    assert s.snapshot.revision == rev + 1
    assert poll(s, 4).allowed
    assert read(s, 0, 4).value == next(i for i,v in enumerate(out) if v.allowed)


@pytest.mark.parametrize('args', [(0,2,1,2,3),(2,2,1,2,3),(1,4097,1,2,3),
                                  (1,2,0,2,3),(1,2,1,0,3),(1,2,1,2,True)])
def test_invalid_geometry(args):
    with pytest.raises(ValueError): Store(L,*args)
