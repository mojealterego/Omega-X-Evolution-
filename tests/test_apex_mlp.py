from dataclasses import replace
from fractions import Fraction
import random
import pytest
from omega_x_evolution.apex_mlp import Layer, Network, infer


def layer(n, m, weight=0, bias=0, multiplier=1, shift=0):
    return Layer(tuple((weight,)*n for _ in range(m)), (bias,)*m, (multiplier,)*m, (shift,)*m)


def network():
    return Network(layer(32,64), layer(64,64), layer(64,8))


def test_exact_architecture_and_zero():
    n = network()
    assert n.macs == 6656
    assert infer(n,(0,)*32) == (0,)*8
    with pytest.raises(ValueError): Network(n.first,n.second,layer(64,7))


def test_relu_saturation_and_signed_rounding():
    n = Network(layer(32,64,bias=-2),layer(64,64,weight=1,bias=1000),
                Layer(tuple((0,)*64 for _ in range(8)),(-3,-1,1,3,999,-999,0,2),(1,)*8,(1,)*8))
    assert infer(n,(0,)*32) == (-2,-1,1,2,127,-128,0,1)
    n = Network(layer(32,64,bias=-2),layer(64,64,weight=1,bias=1),layer(64,8,weight=1))
    assert infer(n,(0,)*32) == (64,)*8


def test_independent_fraction_oracle():
    rng = random.Random(707)
    def random_layer(n,m):
        return Layer(tuple(tuple(rng.randint(-8,7) for _ in range(n)) for _ in range(m)),
                     tuple(rng.randint(-500,500) for _ in range(m)),
                     tuple(rng.randint(1,5) for _ in range(m)), (7,)*m)
    n = Network(random_layer(32,64),random_layer(64,64),random_layer(64,8))
    for _ in range(20):
        x = tuple(rng.randint(-128,127) for _ in range(32))
        expected = x
        for i,l in enumerate((n.first,n.second,n.output)):
            out = []
            for w,b,m,s in zip(l.weights,l.bias,l.multiplier,l.shift):
                exact = Fraction((sum(a*v for a,v in zip(w,expected))+b)*m,2**s)
                rounded = int(abs(exact)+Fraction(1,2)) * (-1 if exact<0 else 1)
                out.append(max(0 if i<2 else -128,min(127,rounded)))
            expected = tuple(out)
        assert infer(n,x) == expected


@pytest.mark.parametrize('bad', [True, -129, 128, 1.0, None])
def test_invalid_input(bad):
    with pytest.raises(ValueError): infer(network(),(bad,)+(0,)*31)


@pytest.mark.parametrize('kwargs', [{'weight':128},{'weight':True},{'bias':1<<31},{'bias':(1<<31)-1,'weight':1},{'multiplier':0},{'shift':32}])
def test_invalid_parameter(kwargs):
    with pytest.raises(ValueError): layer(32,64,**kwargs)


def test_no_mutable_tensor_or_shape_mismatch():
    n=network()
    with pytest.raises(ValueError): replace(n.first,weights=[(0,)*32]*64)
    with pytest.raises(ValueError): replace(n.first,weights=((0,)*31,)*64)
    with pytest.raises(ValueError): infer(n,[0]*32)
    with pytest.raises(ValueError): infer(n,(0,)*31)
