from itertools import combinations
import random
import pytest
from omega_x_evolution.apex_ecc import encode, decode, Status

@pytest.mark.parametrize('word', [0, 1, (1<<64)-1, 0x0123456789abcdef, 1<<63])
def test_exhaustive_single_double_faults(word):
    encoded = encode(word)
    assert decode(encoded).data == word
    assert decode(encoded).status is Status.CLEAN
    for bit in range(72):
        out = decode(encoded ^ (1<<bit))
        assert (out.status, out.data, out.corrected_bit) == (Status.CORRECTED, word, bit)
    for a,b in combinations(range(72), 2):
        out = decode(encoded ^ (1<<a) ^ (1<<b))
        assert out.status is Status.UNCORRECTABLE
        assert out.data is None and out.corrected_bit is None


def test_independent_parity_oracle():
    rng = random.Random(707)
    for _ in range(128):
        word = rng.getrandbits(64)
        code = encode(word)
        positions = [i for i in range(1,72) if i & (i-1)]
        assert sum(((code>>(p-1))&1)<<i for i,p in enumerate(positions)) == word
        for p in (1,2,4,8,16,32,64):
            assert sum((code>>(i-1))&1 for i in range(1,72) if i&p)%2 == 0
        assert code.bit_count()%2 == 0

@pytest.mark.parametrize('bad', [-1, True, 1<<64, 2.0, None])
def test_encode_bad(bad):
    with pytest.raises(ValueError): encode(bad)

@pytest.mark.parametrize('bad', [-1, True, 1<<72, 2.0, None])
def test_decode_bad(bad):
    with pytest.raises(ValueError): decode(bad)


def test_out_of_range_syndrome_denies():
    # Three flipped bits with syndrome 127, outside the shortened code.
    assert decode((1<<0) ^ (1<<61) ^ (1<<65)).status is Status.UNCORRECTABLE
