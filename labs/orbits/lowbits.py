"""Block jumps for signed low-digit recurrences. Standard library only.

For base D = 2**bits and integer tails, one step is
    digit = x % D
    x = multiplier * (x // D) + tails[digit]
The multiplier is the same for every digit. Examples include rounded
fixed-point scaling and affine maps with a power-of-two denominator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from typing import Iterator


def _integer(value: int, label: str) -> int:
    if type(value) is not int:
        raise TypeError(label + " must be an integer")
    return value


def _natural(value: int, label: str) -> int:
    _integer(value, label)
    if value < 0:
        raise ValueError(label + " must be nonnegative")
    return value


def _width(bits: int) -> int:
    if _natural(bits, "bits") not in (1, 2, 4, 8):
        raise ValueError("bits must be 1, 2, 4 or 8")
    return bits


@dataclass(frozen=True)
class Stream:
    """Discarded low digits, earliest in the low bits of byte zero."""
    endpoint: int = field(repr=False)
    count: int
    bits: int
    data: bytes = field(repr=False)

    def __len__(self) -> int:
        return self.count

    def __getitem__(self, index: int) -> int:
        if index < 0:
            index += self.count
        if not 0 <= index < self.count:
            raise IndexError(index)
        shift = index * self.bits
        return (self.data[shift >> 3] >> (shift & 7)) & ((1 << self.bits) - 1)

    def __iter__(self) -> Iterator[int]:
        size, mask = self.bits, (1 << self.bits) - 1
        remaining = self.count
        for byte in self.data:
            for _ in range(min(8 // size, remaining)):
                yield byte & mask
                byte >>= size
                remaining -= 1


@dataclass(frozen=True)
class DigitMap:
    """An immutable map with lazily built per-instance jump tables."""
    bits: int
    multiplier: int
    tails: tuple

    def __post_init__(self):
        _width(self.bits)
        _integer(self.multiplier, "multiplier")
        tails = tuple(self.tails)
        if len(tails) != 1 << self.bits:
            raise ValueError("one tail is required for every possible low digit")
        for item in tails:
            _integer(item, "tail")
        object.__setattr__(self, "tails", tails)

    @classmethod
    def affine(cls, multiplier: int, shift: int, offset: int = 0) -> DigitMap:
        """Return x -> (multiplier*x + offset) >> shift."""
        _width(shift)
        _integer(multiplier, "multiplier")
        _integer(offset, "offset")
        tails = tuple((multiplier * d + offset) >> shift for d in range(1 << shift))
        return cls(shift, multiplier, tails)

    def step(self, x: int) -> int:
        x = _integer(x, "state")
        return self.multiplier * (x >> self.bits) + self.tails[x & ((1 << self.bits) - 1)]

    def _small(self, x: int, n: int) -> tuple:
        code = 0
        b, m, tails = self.bits, self.multiplier, self.tails
        mask = (1 << b) - 1
        for j in range(n):
            digit = x & mask
            code |= digit << (j * b)
            x = m * (x >> b) + tails[digit]
        return x, code

    @cached_property
    def _byte(self) -> tuple:
        return tuple(self._small(x, 8 // self.bits) for x in range(256))

    @cached_property
    def _word(self) -> tuple:
        # Compose two byte tables using only a single additional lookup.
        table = []
        small = self._byte
        factor = self.multiplier ** (8 // self.bits)
        for r in range(65536):
            u, a = small[r & 255]
            u += factor * (r >> 8)
            v, b = small[u & 255]
            table.append((v + factor * (u >> 8), bytes((a, b))))
        return tuple(table)

    def warmup(self, width: int = 8) -> None:
        """Build one reusable table. No orbit state is cached."""
        if _natural(width, "width") not in (8, 16):
            raise ValueError("width must be 8 or 16")
        _ = self._byte if width == 8 else self._word

    def advance(self, seed: int, steps: int, *, width: int = 8, leaf: int = 512) -> int:
        """Jump to an exact endpoint without allocating the digit stream."""
        return self._execute(seed, steps, width, leaf, False)[0]

    def run(self, seed: int, steps: int, *, width: int = 8, leaf: int = 512) -> Stream:
        """Return the exact endpoint plus all discarded low digits."""
        x, data = self._execute(seed, steps, width, leaf, True)
        return Stream(x, steps, self.bits, data)

    def _execute(self, seed, steps, width, leaf, emit):
        seed = _integer(seed, "seed")
        steps = _natural(steps, "steps")
        if _natural(width, "width") not in (8, 16):
            raise ValueError("width must be 8 or 16")
        if _natural(leaf, "leaf") == 0:
            raise ValueError("leaf must be positive")
        if not steps:
            return seed, b""
        b, m, tails = self.bits, self.multiplier, self.tails
        count, tail = divmod(steps, width // b)
        data = bytearray()
        put = data.append if width == 8 else data.extend
        if count:
            table = self._byte if width == 8 else self._word
        base = m ** (width // b)
        mask = (1 << width) - 1
        limit = max(1, leaf // width)
        scale = 1 << b
        powers = {1: base}
        masks = {1: mask}

        def power(k):
            value = powers.get(k)
            if value is None:
                half = power(k // 2)
                value = half * half
                if k & 1:
                    value *= base
                powers[k] = value
            return value

        def jump(x, k):
            """Here x fits within width*k bits."""
            if 0 <= x < scale and tails[x] == x:
                if emit:
                    repeated = x * (255 // (scale - 1))
                    data.extend(bytes((repeated,)) * ((width // 8) * k))
                return x
            if k <= limit:
                if emit:
                    for _ in range(k):
                        y, code = table[x & mask]
                        x = base * (x >> width) + y
                        put(code)
                else:
                    for _ in range(k):
                        x = base * (x >> width) + table[x & mask][0]
                return x
            left = k // 2
            x = lifted(x, left)
            return lifted(x, k - left)

        def lifted(x, k):
            bits = width * k
            if x >= 0 and x.bit_length() <= bits:
                return jump(x, k)
            low_mask = masks.get(k)
            if low_mask is None:
                low_mask = (1 << bits) - 1
                masks[k] = low_mask
            y = jump(x & low_mask, k)
            return y + (x >> bits) * power(k)

        try:
            x = lifted(seed, count) if count else seed
            if tail:
                # Restrict the last partial chunk before literal stepping.
                bits = b * tail
                y, code = self._small(x & ((1 << bits) - 1), tail)
                if emit:
                    data.extend(code.to_bytes((bits + 7) // 8, "little"))
                x = (x >> bits) * m ** tail + y
            return x, bytes(data)
        finally:
            # Release mutually recursive closures, including per-call caches.
            del jump, lifted, power
