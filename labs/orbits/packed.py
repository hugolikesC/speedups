"""Weighted prefix extrema and run counts for packed, little-endian bits."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Optional


@dataclass(frozen=True)
class Stats:
    """Extrema include the empty prefix. The first occurrence wins ties."""
    length: int
    ones: int
    runs: int
    first: Optional[int]
    last: Optional[int]
    minimum: int
    minimum_after: int
    maximum: int
    maximum_after: int
    zero_weight: int
    one_weight: int

    @property
    def zeros(self) -> int:
        return self.length - self.ones

    @property
    def score(self) -> int:
        return self.zeros * self.zero_weight + self.ones * self.one_weight

    @property
    def one_runs(self) -> int:
        return (self.runs + (self.first or 0)) // 2

    @property
    def zero_runs(self) -> int:
        return self.runs - self.one_runs

    def then(self, right: Stats) -> Stats:
        """Concatenate in constant many integer operations, without bit data."""
        if (self.zero_weight, self.one_weight) != (right.zero_weight, right.one_weight):
            raise ValueError("the two weight pairs must agree")
        if not self.length:
            return right
        if not right.length:
            return self
        score = self.score
        lo, li = self.minimum, self.minimum_after
        hi, hi_index = self.maximum, self.maximum_after
        if score + right.minimum < lo:
            lo, li = score + right.minimum, self.length + right.minimum_after
        if score + right.maximum > hi:
            hi, hi_index = score + right.maximum, self.length + right.maximum_after
        return Stats(self.length + right.length, self.ones + right.ones,
                     self.runs + right.runs - (self.last == right.first),
                     self.first, right.last, lo, li, hi, hi_index,
                     self.zero_weight, self.one_weight)


def _small(code, count, zero, one):
    score = lo = hi = lo_at = hi_at = 0
    for k in range(1, count + 1):
        score += one if code & 1 else zero
        code >>= 1
        if score < lo:
            lo, lo_at = score, k
        if score > hi:
            hi, hi_at = score, k
    return score, lo, lo_at, hi, hi_at


@lru_cache(maxsize=8)
def _table(zero, one):
    return tuple(_small(b, 8, zero, one) for b in range(256))


def _popcount(value):
    if hasattr(int, "bit_count"):
        return value.bit_count()
    return bin(value).count("1")  # Python 3.9


def scan(data: bytes, length: Optional[int] = None, *,
         zero: int = 1, one: int = -1) -> Stats:
    """Summarize up to 'length' bits from bytes. Bit zero comes first.

    Extra bits in the final byte and any extra trailing bytes are ignored.
    Negative, positive and zero integer weights are supported.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("data must be bytes or bytearray")
    if length is None:
        length = len(data) * 8
    if any(type(x) is not int for x in (length, zero, one)):
        raise TypeError("length and weights must be integers")
    if not 0 <= length <= len(data) * 8:
        raise ValueError("length outside input")
    if not length:
        return Stats(0, 0, 0, None, None, 0, 0, 0, 0, zero, one)
    size, tail = divmod(length, 8)
    payload = data[:(length + 7) // 8]
    code = int.from_bytes(payload, "little")
    if code.bit_length() > length:
        code &= (1 << length) - 1
    ones = _popcount(code)
    first = code & 1
    last = code >> (length - 1)
    if ones == 0 or ones == length:
        score = length * (one if ones else zero)
        return Stats(length, ones, 1, first, last,
                     min(0, score), length if score < 0 else 0,
                     max(0, score), length if score > 0 else 0, zero, one)
    # XOR contains one extra transition if the last bit is a one.
    runs = 1 + _popcount(code ^ (code >> 1)) - last
    score = lo = hi = lo_at = hi_at = 0
    table = _table(zero, one)
    for i in range(size):
        delta, a, ai, b, bi = table[payload[i]]
        if score + a < lo:
            lo, lo_at = score + a, 8 * i + ai
        if score + b > hi:
            hi, hi_at = score + b, 8 * i + bi
        score += delta
    if tail:
        _, a, ai, b, bi = _small(payload[size], tail, zero, one)
        if score + a < lo:
            lo, lo_at = score + a, 8 * size + ai
        if score + b > hi:
            hi, hi_at = score + b, 8 * size + bi
    return Stats(length, ones, runs, first, last, lo, lo_at, hi, hi_at, zero, one)
