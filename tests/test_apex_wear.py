from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import pytest
from omega_x_evolution.apex_shield import Limits, Telemetry
from omega_x_evolution.apex_wear import WearStore

L = Limits(100,43000,1024,600000,650000,1000)
T = Telemetry(0,25000,0,False,False,False)


def test_balanced_copy_on_write_and_exhaustion():
    s=WearStore(L,1,3,2)
    for i in range(6):
        assert s.write(i,0,i,T,now=0).allowed
        assert s.snapshot.mapping==(i%3,)
    before=s.snapshot
    assert before.wear==(2,2,2)
    assert not s.write(6,0,7,T,now=0).allowed
    assert s.snapshot==before


def test_read_charges_physical_row_and_preserves_data():
    s=WearStore(L,2,3,3)
    assert s.write(0,0,0xffffffff,T,now=0).allowed
    assert s.write(1,1,42,T,now=1).allowed
    a=s.read(2,0,T,now=2)
    assert a.allowed and a.value==0xffffffff
    assert s.snapshot.wear==(2,1,0)
    assert s.write(3,0,7,T,now=3).allowed
    assert s.snapshot.mapping==(2,1)
    assert s.read(4,1,T,now=4).value==42
    assert s.read(5,0,T,now=5).value==7


def test_shield_and_atomic_denial():
    s=WearStore(L,1,2,2)
    before=s.snapshot
    for telem,now,mode,td in [(T,101,'qpi',80),(replace(T,temp_mc=43000),0,'qpi',80),(T,0,'xip',99),(None,0,'qpi',80)]:
        assert not s.write(0,0,1,telem,now=now,mode=mode,deselect_ns=td).allowed
        assert s.snapshot==before
    assert not s.read(0,0,T,now=0).allowed
    assert s.write(0,0,1,T,now=5).allowed
    before=s.snapshot
    assert not s.read(1,0,T,now=4).allowed
    assert not s.write(0,0,2,T,now=5).allowed
    assert s.snapshot==before


def test_concurrent_revision_and_isolated_rows():
    s=WearStore(L,2,3,5)
    with ThreadPoolExecutor(max_workers=8) as p:
        results=list(p.map(lambda i:s.write(0,0,i,T,now=0),range(32)))
    assert sum(r.allowed for r in results)==1
    assert s.snapshot.revision==1 and sum(s.snapshot.wear)==1
    assert s.read(1,0,T,now=0).value==next(i for i,r in enumerate(results) if r.allowed)
    assert not s.read(2,1,T,now=0).allowed


@pytest.mark.parametrize('args', [(0,2,1),(2,2,1),(True,3,1),(1,4097,1),(1,2,0)])
def test_invalid_geometry(args):
    with pytest.raises(ValueError): WearStore(L,*args)


def test_read_wear_and_rewrite_on_spare():
    s=WearStore(L,1,2,2)
    assert s.write(0,0,11,T,now=0).allowed
    assert s.read(1,0,T,now=0).value==11
    before=s.snapshot
    assert not s.read(2,0,T,now=0).allowed
    assert s.snapshot==before
    assert s.write(2,0,12,T,now=0).allowed
    assert s.read(3,0,T,now=0).value==12


@pytest.mark.parametrize('value', [True,-1,2**32,0.0,None])
def test_bad_data(value):
    s=WearStore(L,1,2,2)
    assert not s.write(0,0,value,T,now=0).allowed
    assert s.snapshot.revision==0
