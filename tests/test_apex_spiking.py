from dataclasses import replace
import pytest
from omega_x_evolution.apex_spiking import Config, Network, DeltaEncoder


def network():
    return Network(Config(4, 2, 2, 1, 16, 1), ((4, 0), (0, 4)))


def test_sparse_delta_encoder_residual():
    e = DeltaEncoder(2, 3)
    assert e.step((2, -2)) == ()
    assert e.step((7, -7)) == ((0, 1), (1, -1))
    assert e.reconstruction == (3, -3)
    assert e.step((7, -7)) == ((0, 1), (1, -1))
    assert e.reconstruction == (6, -6)
    assert e.step((7, -7)) == ()


def test_sparse_signed_spikes_and_no_reward():
    n = network()
    out = n.step(0, 1, ((0, 1), (1, -1)), 0)
    assert out.spikes == (0,)
    assert out.synaptic_ops == 4
    assert n.snapshot.membrane == (0, -4)
    assert n.snapshot.weights == ((4, 0), (0, 4))


def test_positive_and_negative_modulation():
    n = network()
    assert n.step(0, 1, ((0, 1),), 1).spikes == (0,)
    assert n.snapshot.weights[0][0] == 5
    assert n.step(1, 2, ((0, 1),), -1).spikes == (0,)
    assert n.snapshot.weights[0][0] == 4


def test_trace_decay_and_depression():
    n = network()
    n.step(0, 1, ((0, 1),), 0)
    n.step(1, 2, ((1, 1),), 1)
    assert n.snapshot.weights[0][1] == -1
    n.step(2, 100, (), 0)
    assert n.snapshot.pre == (0, 0) and n.snapshot.post == (0, 0)


def test_membrane_and_weight_saturation():
    n = Network(Config((1<<23)-1, 1, 1, 0, 16, 2), ((-128,),))
    n.step(0, 1, ((0, 1),), 127)
    assert n.snapshot.membrane == (-128,)
    n = Network(Config(1, 1, 1, 0, 16, 2), ((127,),))
    for i in range(4):
        n.step(i, i+1, ((0, 1),), 127)
    assert n.snapshot.weights == ((127,),)
    n = Network(Config(1, 1, 1, 0, 16, 2), ((-128,),))
    n.step(0, 1, ((0, -1),), 127)
    assert n.snapshot.weights == ((-128,),)


@pytest.mark.parametrize('revision,now,events,reward', [(True,1,(),0),(1,1,(),0),
    (0,0,(),0),(0,1,((0,1),(0,-1)),0),(0,1,((2,1),),0),
    (0,1,((1,1),(0,1)),0),(0,1,((0,True),),0),(0,1,(),128),(0,1,[],0)])
def test_invalid_transition_atomic(revision, now, events, reward):
    n = network(); before = n.snapshot
    with pytest.raises(ValueError): n.step(revision,now,events,reward)
    assert n.snapshot == before


def test_replay_and_event_accounting():
    def run():
        n = network()
        results = [n.step(i, i+1, events, reward) for i,(events,reward) in enumerate([
            (((0,1),),1), ((),0), (((1,1),),-1), (((0,-1),(1,1)),2)])]
        return n.snapshot, results
    a,b=run(),run()
    assert a==b and sum(x.synaptic_ops for x in a[1])==8


def test_delta_invalid_atomic_and_limits():
    e=DeltaEncoder(2,3); before=e.reconstruction
    for sample in ((True,0), (32768,0), (0,), [0,0]):
        with pytest.raises(ValueError): e.step(sample)
        assert e.reconstruction==before


def test_invalid_parameters():
    with pytest.raises(ValueError): Config(0,1,1,1,16,1)
    with pytest.raises(ValueError): Config(1,1,1,1,0,1)
    with pytest.raises(ValueError): Network(Config(1,1,1,1,16,1), ((128,),))
    with pytest.raises(ValueError): Network(Config(1,1,1,1,16,1), ((1,),(1,2)))


def test_signed_int24_membrane_saturates_and_dense_learning_count_is_separate():
    n=Network(Config((1<<23)-1,0,1,0,16,1), ((-128,)*32,))
    events=tuple((i,1) for i in range(32))
    for i in range(2049):
        out=n.step(i,i+1,events,0)
    assert n.snapshot.membrane==(-(1<<23),)
    assert out.synaptic_ops==32 and out.plasticity_pairs==0
    assert n.step(2049,2050,(),1).plasticity_pairs==32
