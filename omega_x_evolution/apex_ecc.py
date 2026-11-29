"""Extended shortened Hamming SECDED (72,64), bit positions 1..72.

Corrects one flipped bit, detects all two-bit faults; no guarantee for three
or more. Uncorrectable words never return payload. Pure software codec.
"""
from dataclasses import dataclass
from enum import Enum

_PARITY = (1, 2, 4, 8, 16, 32, 64)
_DATA = tuple(p for p in range(1, 72) if p not in _PARITY)
_MASKS = tuple(sum(1 << (p-1) for p in range(1,72) if p & q) for q in _PARITY)


class Status(Enum):
    CLEAN = 'clean'
    CORRECTED = 'corrected'
    UNCORRECTABLE = 'uncorrectable'


@dataclass(frozen=True, slots=True)
class Decoded:
    status: Status
    data: int | None
    corrected_bit: int | None = None


def _word(value: int, bits: int) -> None:
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(f'expected unsigned {bits}-bit integer')


def encode(data: int) -> int:
    _word(data, 64)
    code = sum(((data >> i) & 1) << (p-1) for i,p in enumerate(_DATA))
    for p,mask in zip(_PARITY, _MASKS):
        code |= ((code & mask).bit_count() & 1) << (p-1)
    return code | ((code.bit_count() & 1) << 71)


def decode(code: int) -> Decoded:
    _word(code, 72)
    syndrome = sum(p for p,mask in zip(_PARITY,_MASKS) if (code & mask).bit_count() & 1)
    odd = code.bit_count() & 1
    if syndrome > 71 or (syndrome and not odd):
        return Decoded(Status.UNCORRECTABLE, None)
    bit = (syndrome-1 if syndrome else 71) if odd else None
    if bit is not None:
        code ^= 1 << bit
    data = sum(((code >> (p-1)) & 1) << i for i,p in enumerate(_DATA))
    return Decoded(Status.CLEAN if bit is None else Status.CORRECTED, data, bit)
