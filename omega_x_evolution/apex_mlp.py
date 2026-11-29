"""Fixed-shape INT8 32->64->64->8 inference; advisory scores only.

Symmetric zero-point, per-output integer multiplier / 2**shift, ties away
from zero, saturating INT8 and hidden ReLU. No hardware or trained weights.
"""
from dataclasses import dataclass


def _integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def _vector(v, n, lo, hi):
    return type(v) is tuple and len(v) == n and all(_integer(x, lo, hi) for x in v)


@dataclass(frozen=True, slots=True)
class Layer:
    weights: tuple[tuple[int, ...], ...]
    bias: tuple[int, ...]
    multiplier: tuple[int, ...]
    shift: tuple[int, ...]

    def __post_init__(self):
        w = self.weights
        if (type(w) is not tuple or len(w) not in (8,64) or type(w[0]) is not tuple
                or len(w[0]) not in (32,64)):
            raise ValueError('invalid weight shape')
        n, m = len(w[0]), len(w)
        if (not all(_vector(row,n,-128,127) for row in w)
                or not _vector(self.bias,m,-2**31,2**31-1)
                or not _vector(self.multiplier,m,1,2**31-1)
                or not _vector(self.shift,m,0,31)):
            raise ValueError('invalid quantized parameters')
        # Bound every intermediate sum in any accumulation order.
        if any(abs(b)+128*sum(abs(v) for v in row)>2**31-1 for row,b in zip(w,self.bias)):
            raise ValueError('potential INT32 accumulator overflow')

    @property
    def shape(self):
        return len(self.weights[0]), len(self.weights)


@dataclass(frozen=True, slots=True)
class Network:
    first: Layer
    second: Layer
    output: Layer

    def __post_init__(self):
        layers = (self.first,self.second,self.output)
        if any(type(l) is not Layer for l in layers) or tuple(l.shape for l in layers)!=((32,64),(64,64),(64,8)):
            raise ValueError('expected fixed 32-64-64-8 architecture')

    @property
    def macs(self):
        return 6656


def _requantize(value, multiplier, shift):
    p = value*multiplier
    magnitude = (abs(p)+(1<<(shift-1)))>>shift if shift else abs(p)
    return -magnitude if p<0 else magnitude


def infer(network: Network, inputs: tuple[int, ...]) -> tuple[int, ...]:
    if type(network) is not Network or not _vector(inputs,32,-128,127):
        raise ValueError('expected typed model and 32 INT8 inputs')
    x = inputs
    for i,l in enumerate((network.first,network.second,network.output)):
        low = 0 if i<2 else -128
        x = tuple(max(low,min(127,_requantize(b+sum(a*v for a,v in zip(row,x)),m,s)))
                  for row,b,m,s in zip(l.weights,l.bias,l.multiplier,l.shift))
    return x
