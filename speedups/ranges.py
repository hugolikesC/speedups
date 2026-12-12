"""Exact selection and frequency queries on arbitrary slices of a static sequence."""
from __future__ import annotations

from array import array
from bisect import bisect_left
from operator import index
from typing import Iterable, SupportsIndex

_MASK = tuple((1 << i) - 1 for i in range(64))


def _partition(ranks: list[int], bit: int):
    """Pack routing decisions and stably separate zero and one children."""
    left: list[int] = []
    right: list[int] = []
    words = array("Q")
    prefix = array("I" if len(ranks) < 1 << (8 * array("I").itemsize) else "Q")
    word = 0
    # The final word also handles rank(len(ranks)) at an exact word boundary.
    for pos, value in enumerate(ranks):
        if value & bit:
            word |= 1 << (pos & 63)
            right.append(value)
        else:
            left.append(value)
        if (pos & 63) == 63:
            words.append(word)
            prefix.append(len(right) - word.bit_count())
            word = 0
    words.append(word)
    prefix.append(len(right) - word.bit_count())
    zeros = len(left)
    left.extend(right)
    return left, (zeros, prefix, words)


class RangeIndex:
    """A read-only wavelet matrix over integer samples, in their original order.

    Build once. Each query uses a half-open interval [start, stop) with
    0 <= start <= stop <= len(self). Ranks are zero based. Values may be
    arbitrarily large, signed or repeated. All outputs are Python integers.
    """

    __slots__ = ("_size", "_values", "_layers")

    def __init__(self, samples: Iterable[SupportsIndex]):
        data = list(map(index, samples))
        self._size = len(data)
        self._values = tuple(sorted(set(data)))
        self._layers: list[tuple[int, array, array]] = []
        distinct = len(self._values)
        if distinct <= 1:
            return
        encode = {x: i for i, x in enumerate(self._values)}
        ranks = [encode[x] for x in data]
        del data, encode
        for shift in reversed(range((distinct - 1).bit_length())):
            ranks, layer = _partition(ranks, 1 << shift)
            self._layers.append(layer)

    def __len__(self) -> int:
        return self._size

    @property
    def distinct(self) -> int:
        """Number of different integers in the entire input."""
        return len(self._values)

    @property
    def routing_bytes(self) -> int:
        """Logical packed buffer size, excluding the value table and Python overhead."""
        return sum(len(a) * a.itemsize + len(b) * b.itemsize for _, a, b in self._layers)

    def _bounds(self, start: SupportsIndex, stop: SupportsIndex) -> tuple[int, int]:
        i, j = index(start), index(stop)
        if not 0 <= i <= j <= self._size:
            raise IndexError("expected 0 <= start <= stop <= len(index)")
        return i, j

    def kth(self, start: SupportsIndex, stop: SupportsIndex, k: SupportsIndex) -> int:
        """Return sorted(samples[start:stop])[k] for 0 <= k < stop - start."""
        i, j = self._bounds(start, stop)
        k = index(k)
        if not 0 <= k < j - i:
            raise IndexError("rank outside interval")
        code = 0
        masks = _MASK
        for split, prefix, words in self._layers:
            a, b = i >> 6, j >> 6
            x = prefix[a] + (words[a] & masks[i & 63]).bit_count()
            y = prefix[b] + (words[b] & masks[j & 63]).bit_count()
            zeros = j - i - (y - x)
            code <<= 1
            if k < zeros:
                i -= x
                j -= y
            else:
                code |= 1
                k -= zeros
                i = split + x
                j = split + y
        return self._values[code]

    def median_low(self, start: SupportsIndex, stop: SupportsIndex) -> int:
        """Return the middle sample, taking the smaller one for even lengths."""
        i, j = self._bounds(start, stop)
        return self.kth(i, j, (j - i - 1) // 2)

    def _less(self, i: int, j: int, rank: int) -> int:
        if rank == 0 or i == j:
            return 0
        if rank == len(self._values):
            return j - i
        answer = 0
        bit = 1 << (len(self._layers) - 1)
        masks = _MASK
        for split, prefix, words in self._layers:
            a, b = i >> 6, j >> 6
            x = prefix[a] + (words[a] & masks[i & 63]).bit_count()
            y = prefix[b] + (words[b] & masks[j & 63]).bit_count()
            if rank & bit:
                answer += j - i - (y - x)
                i = split + x
                j = split + y
            else:
                i -= x
                j -= y
            if i == j:
                break
            bit >>= 1
        return answer

    def count_less(self, start: SupportsIndex, stop: SupportsIndex, value: SupportsIndex) -> int:
        """Count samples strictly below value in [start, stop)."""
        i, j = self._bounds(start, stop)
        return self._less(i, j, bisect_left(self._values, index(value)))

    def count(self, start: SupportsIndex, stop: SupportsIndex,
              low: SupportsIndex, high: SupportsIndex) -> int:
        """Count samples with low <= sample < high in [start, stop)."""
        i, j = self._bounds(start, stop)
        lo = bisect_left(self._values, index(low))
        hi = bisect_left(self._values, index(high))
        if lo >= hi:
            return 0
        return self._less(i, j, hi) - self._less(i, j, lo)

    @classmethod
    def from_numpy(cls, samples) -> RangeIndex:
        """Build on a 1-D integer ndarray with NumPy 2+. The result is standalone."""
        import sys
        import numpy as np

        if not isinstance(samples, np.ndarray) or samples.ndim != 1 or samples.dtype.kind not in "iub":
            raise TypeError("expected a one-dimensional integer ndarray")
        if isinstance(samples, np.ma.MaskedArray):
            raise TypeError("masked inputs are unsupported")
        symbols, ranks = np.unique(np.asarray(samples), return_inverse=True)
        result = cls(())
        result._size = n = len(samples)
        result._values = tuple(map(int, symbols.tolist()))
        if len(symbols) <= 1:
            return result
        ranks = ranks.reshape(-1)
        # Partition small codes instead of moving the original, possibly wide, values.
        if len(symbols) <= 256:
            ranks = ranks.astype(np.uint8)
        elif len(symbols) <= 65536:
            ranks = ranks.astype(np.uint16)
        width = (len(symbols) - 1).bit_length()
        for shift in reversed(range(width)):
            right = (ranks & (1 << shift)) != 0
            packed = np.packbits(right, bitorder="little").tobytes()
            words = array("Q")
            words.frombytes(packed.ljust(8 * (n // 64 + 1), b"\0"))
            if sys.byteorder == "big":
                words.byteswap()
            prefix = array("I" if n < 1 << (8 * array("I").itemsize) else "Q")
            counts = np.bitwise_count(np.frombuffer(words, dtype=np.uint64))
            totals = np.empty(len(words), dtype=f"u{prefix.itemsize}")
            totals[0] = 0
            np.cumsum(counts[:-1], dtype=totals.dtype, out=totals[1:])
            prefix.frombytes(totals.tobytes())
            split = n - int(totals[-1]) - int(counts[-1])
            result._layers.append((split, prefix, words))
            if shift:
                # Mixed masks tend to favor integer gathers. Already grouped bits
                # favor direct Boolean slices. This probe only affects speed.
                if n >= 2048 and np.count_nonzero(right[1:513] != right[:512]) >= 32:
                    ranks = np.concatenate((ranks[np.flatnonzero(~right)],
                                            ranks[np.flatnonzero(right)]))
                else:
                    ranks = np.concatenate((ranks[~right], ranks[right]))
        return result

    def kth_numpy(self, queries) -> list[int]:
        """Select many ranks at once with NumPy 2+. Pass an integer array of (i, j, k) rows."""
        import numpy as np

        if (not isinstance(queries, np.ndarray) or queries.ndim != 2
                or queries.shape[1] != 3 or queries.dtype.kind not in "iu"
                or isinstance(queries, np.ma.MaskedArray)):
            raise TypeError("expected an integer ndarray with shape (queries, 3)")
        raw = np.asarray(queries)
        # For small batches, scalar rank queries avoid setting up many ufuncs.
        if len(raw) <= 16:
            return [self.kth(i, j, k) for i, j, k in raw.tolist()]
        if raw.min() < 0 or raw.max() > self._size:
            raise IndexError("invalid range or rank")
        i, j, k = np.ascontiguousarray(raw.T, dtype=np.intp)
        if np.any(k >= j - i):
            raise IndexError("rank outside interval")
        masks = np.array(_MASK, dtype=np.uint64)
        codes = np.zeros(len(i), dtype=np.intp)
        for split, prefix, words in self._layers:
            p = np.frombuffer(prefix, dtype=f"u{prefix.itemsize}")
            w = np.frombuffer(words, dtype=np.uint64)
            a, b = i >> 6, j >> 6
            # np.intp prevents unsigned subtractions from wrapping.
            x = p[a].astype(np.intp) + np.bitwise_count(w[a] & masks[i & 63])
            y = p[b].astype(np.intp) + np.bitwise_count(w[b] & masks[j & 63])
            zeros = (j - i) - (y - x)
            right = k >= zeros
            codes <<= 1
            codes |= right
            i = np.where(right, split + x, i - x)
            j = np.where(right, split + y, j - y)
            k = np.where(right, k - zeros, k)
        return [self._values[r] for r in codes.tolist()]
