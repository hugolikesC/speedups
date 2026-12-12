"""Exact dot and cosine ranking of finite binary vectors, Python 3.10+."""

from array import array
from heapq import heapify, heapreplace
from math import sqrt
from operator import index


# Only coordinate bytes 0 and 1 are legal. Map every other byte to a
# character rejected by int(base=2), including ASCII spaces and underscores.
_BITS = b"01" + b"x"*254


def _bit(value):
    if isinstance(value, (int, float)) and value in (0, 1):
        return int(value)
    raise ValueError("coordinates must be zero or one")


def _encode(row, d):
    if isinstance(row, int):
        if d is None:
            raise ValueError("integer masks require an explicit dimension")
        if row < 0 or row.bit_length() > d:
            raise ValueError("mask does not fit the dimension")
        return int(row), d
    if isinstance(row, (bytes, bytearray)):
        raw = row
    elif isinstance(row, (list, tuple)):
        try:
            raw = bytes(row)
        except TypeError:
            raw = bytes(map(_bit, row))
    else:
        raw = bytes(map(_bit, row))
    if not raw or (d is not None and len(raw) != d):
        raise ValueError("vectors must have equal, positive dimensions")
    try:
        # Coordinate 0 is the least significant bit.
        return int(raw.translate(_BITS)[::-1], 2), len(raw)
    except ValueError:
        raise ValueError("coordinates must be zero or one") from None


class BinaryIndex:
    """Packed binary rows with exact ranking and stable, zero-based IDs.

    Supply dimension for integer masks or an empty index. Other inputs
    are sequences of individual 0/1 coordinates in increasing bit order.
    """

    def __init__(self, rows, *, dimension=None):
        d = None if dimension is None else index(dimension)
        if d is not None and d <= 0:
            raise ValueError("dimension must be positive")
        masks, weights = [], []
        largest, smallest = 0, None
        for row in rows:
            if isinstance(row, int) and dimension is None:
                raise ValueError("integer masks require an explicit dimension")
            mask, d = _encode(row, d)
            w = mask.bit_count()
            largest = max(largest, w)
            if w and (smallest is None or w < smallest):
                smallest = w
            masks.append(mask)
            weights.append(w)
        if d is None:
            raise ValueError("an empty index requires an explicit dimension")
        self._dimension = d
        self._masks = tuple(masks)
        self._scale = largest*largest
        # With one positive row weight, even cosine order equals dot order.
        self._uniform = largest if smallest == largest else 0
        if self._uniform or not largest:
            self._weights = None
        else:
            code = next(t for t in "BHIQ" if largest.bit_length() <= 8*array(t).itemsize)
            self._weights = array(code, weights)

    @property
    def dimension(self):
        return self._dimension

    def __len__(self):
        return len(self._masks)

    def search(self, query, k=10, metric="cosine"):
        """Return (row ID, score) pairs in descending order with stable ties."""
        if metric not in ("dot", "cosine"):
            raise ValueError("expected dot or cosine")
        k = index(k)
        if k < 0:
            raise ValueError("k must be nonnegative")
        q, _ = _encode(query, self.dimension)
        n = len(self)
        k = min(k, n)
        if not k:
            return []
        cosine = metric == "cosine"
        if not q or not self._scale:
            return [(i, 0.0 if cosine else 0) for i in range(k)]
        rows = self._masks
        if not cosine or self._uniform:
            heap = [((rows[i] & q).bit_count(), -i) for i in range(k)]
            heapify(heap)
            cutoff = heap[0][0]
            for i in range(k, n):
                c = (rows[i] & q).bit_count()
                if c > cutoff:
                    heapreplace(heap, (c, -i))
                    cutoff = heap[0][0]
            heap.sort(reverse=True)
            if not cosine:
                return [(-i, c) for c, i in heap]
            den = q.bit_count()*self._uniform
            return [(-i, sqrt(c*c/den)) for c, i in heap]

        # Strictly distinct fractions c*c/w differ by at least 1/scale.
        # Hence the floored integer keys preserve order exactly.
        weights, scale = self._weights, self._scale
        heap = []
        for i in range(k):
            c = (rows[i] & q).bit_count()
            w = weights[i] or 1
            heap.append((c*c*scale//w, -i, c, w))
        heapify(heap)
        root_sq, root_w = heap[0][2]**2, heap[0][3]
        for i in range(k, n):
            c = (rows[i] & q).bit_count()
            w = weights[i]
            # A zero row always loses this strict test. A new exact tie
            # also loses, as its ID is greater than every retained ID.
            if c*c*root_w > root_sq*w:
                heapreplace(heap, (c*c*scale//w, -i, c, w))
                root_sq, root_w = heap[0][2]**2, heap[0][3]
        heap.sort(reverse=True)
        qw = q.bit_count()
        return [(-i, sqrt(c*c/(qw*w))) for _, i, c, w in heap]
