#!/usr/bin/env python3
"""Exact finite orbits of H(x) = floor(3*x/2). Python 3.9+, standard library.

simulate(x, n) returns an exact endpoint, packed parity trace, counts and
prefix extrema. Use engine="literal" for the reference implementation or
engine="runs" for an input with long, predictable stretches of parity.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass, field
from typing import Iterator, NamedTuple


if __package__:
    from .lowbits import DigitMap, _natural
    from .packed import Stats, scan
else:
    from lowbits import DigitMap, _natural
    from packed import Stats, scan


HALF_TRIPLE = DigitMap.affine(3, 1)


@dataclass(frozen=True)
class Trace:
    """Bit i of 'parity' is the parity before step i, counting from zero.

    Prefix extrema include the empty prefix. Ties select the earliest prefix.
    A run may be clipped at either boundary of the requested interval.
    """
    seed: int = field(repr=False)
    endpoint: int = field(repr=False)
    rounds: int
    parity: int = field(repr=False)
    odd: int
    runs: int
    minimum: int
    minimum_after: int
    maximum: int
    maximum_after: int

    @property
    def even(self) -> int:
        return self.rounds - self.odd

    @property
    def score(self) -> int:
        return 2 * self.even - self.odd

    @property
    def even_runs(self) -> int:
        return (self.runs + 1 - (self.parity & 1)) // 2

    @property
    def odd_runs(self) -> int:
        return self.runs - self.even_runs

    def packed(self) -> bytes:
        """First step in bit zero of byte zero. Unused high bits are zero."""
        return self.parity.to_bytes((self.rounds + 7) // 8, "little")

    def then(self, other: Trace) -> Trace:
        """Concatenate consecutive intervals, merging a shared boundary run."""
        if self.endpoint != other.seed:
            raise ValueError("endpoint and next seed must agree")
        stats = self.stats().then(other.stats())
        return _from_stats(self.seed, other.endpoint,
                           self.parity | (other.parity << self.rounds), stats)

    def stats(self) -> Stats:
        first = self.parity & 1 if self.rounds else None
        last = self.parity >> (self.rounds - 1) if self.rounds else None
        return Stats(self.rounds, self.odd, self.runs, first, last,
                     self.minimum, self.minimum_after, self.maximum,
                     self.maximum_after, 2, -1)

    def as_dict(self, full: bool = False) -> dict:
        """Compact output by default. Full output uses hexadecimal integers."""
        result = dict(rounds=self.rounds, odd=self.odd, even=self.even,
                      runs=self.runs, odd_runs=self.odd_runs,
                      even_runs=self.even_runs, score=self.score,
                      minimum=self.minimum, minimum_after=self.minimum_after,
                      maximum=self.maximum, maximum_after=self.maximum_after,
                      seed_bits=self.seed.bit_length(),
                      endpoint_bits=self.endpoint.bit_length(),
                      endpoint_low64=f"{self.endpoint & ((1 << 64) - 1):016x}",
                      parity_sha256=hashlib.sha256(self.packed()).hexdigest())
        if full:
            result.update(seed_hex=hex(self.seed), endpoint_hex=hex(self.endpoint),
                          parity_hex=hex(self.parity))
        return result


def _from_stats(seed: int, x: int, parity: int, s: Stats) -> Trace:
    return Trace(seed, x, s.length, parity, s.ones, s.runs, s.minimum,
                 s.minimum_after, s.maximum, s.maximum_after)


def _literal(x: int, n: int) -> tuple:
    # Write the bits into bytes. Appending single bits to a growing integer
    # on every iteration would add a separate quadratic cost.
    data = bytearray((n + 7) // 8)
    for i in range(n):
        data[i >> 3] |= (x & 1) << (i & 7)
        x += x >> 1
    return x, data


class Run(NamedTuple):
    odd: int
    length: int
    endpoint: int


_LOW = (1 << 64) - 2
_THREES = tuple(3 ** i for i in range(65))


def valuation_runs(seed: int, rounds: int) -> Iterator[Run]:
    """Yield exact homogeneous runs, clipping the last to the budget."""
    x = _natural(seed, "seed")
    remaining = _natural(rounds, "rounds")
    while remaining:
        bit = x & 1
        # v2(x - bit), normally requiring only the low machine word.
        low = x & _LOW
        if not low:
            if x < 2:  # 0 and 1 are fixed, so the run never changes.
                yield Run(bit, remaining, x)
                return
            low = x - bit
        length = min(remaining, (low & -low).bit_length() - 1)
        factor = _THREES[length] if length <= 64 else 3 ** length
        # For length >= 1, x >> length equals (x - bit) >> length.
        x = (x >> length) * factor + bit
        remaining -= length
        yield Run(bit, length, x)


def _run_trace(seed: int, n: int) -> tuple:
    data = bytearray((n + 7) // 8)
    pos = 0
    x = seed
    for odd, length, x in valuation_runs(seed, n):
        if odd:
            first, offset = divmod(pos, 8)
            end, last = divmod(pos + length, 8)
            if end == first:
                data[first] |= ((1 << length) - 1) << offset
            else:
                data[first] |= 255 ^ ((1 << offset) - 1)
                if end > first + 1:
                    data[first + 1:end] = b"\xff" * (end - first - 1)
                if last:
                    data[end] = (1 << last) - 1
        pos += length
    return x, data


def simulate(seed: int, rounds: int, *, engine: str = "block",
             width: int = 8, leaf: int = 512) -> Trace:
    """Advance exactly 'rounds' steps. The default jump table has 256 rows.

    Leaf is a target number of steps before switching to iterative table
    lookup. The algorithm rounds this down to a whole number of chunks,
    with a minimum of one. The 16-bit table is optional and larger.
    """
    seed = _natural(seed, "seed")
    n = _natural(rounds, "rounds")
    if engine == "block":
        result = HALF_TRIPLE.run(seed, n, width=width, leaf=leaf)
        x, data = result.endpoint, result.data
    elif engine == "runs":
        x, data = _run_trace(seed, n)
    elif engine == "literal":
        x, data = _literal(seed, n)
    else:
        raise ValueError("engine must be block, runs or literal")
    return _from_stats(seed, x, int.from_bytes(data, "little"),
                       scan(data, n, zero=2, one=-1))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=lambda s: int(s, 0), help="nonnegative decimal or 0x hexadecimal")
    parser.add_argument("rounds", type=int, help="nonnegative step budget")
    parser.add_argument("--engine", choices=("block", "runs", "literal"), default="block")
    parser.add_argument("--width", type=int, choices=(8, 16), default=8)
    parser.add_argument("--leaf", type=int, default=512)
    parser.add_argument("--full", action="store_true", help="also include seed, endpoint and parity in hex")
    args = parser.parse_args()
    try:
        answer = simulate(args.seed, args.rounds, engine=args.engine, width=args.width, leaf=args.leaf)
    except (TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(answer.as_dict(full=args.full), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
