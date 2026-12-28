"""Reduce whole byte snapshots using exact matches with the previous revision."""
from __future__ import annotations

from typing import Callable, Generic, NamedTuple, TypeVar


_Summary = TypeVar("_Summary")
_THRESHOLD = 4096


class _Version(NamedTuple):
    data: bytes
    answer: object
    # With no tree, phase 1 means one sign of reuse, negative means back off.
    phase: int = 0
    width: int = 0
    leaves: list | None = None
    root: tuple | None = None


def _related(old, data):
    """Cheap evidence for building a tree. Never used to accept a summary."""
    size = len(old)
    shift = len(data) - size
    for p in (size // 4, size * 3 // 4):
        probe = old[p:p + 256]
        if data.startswith(probe, p):
            return True
        if shift and p + shift >= 0 and data.startswith(probe, p + shift):
            return True
    mid = size // 2
    return old[mid:mid + 256] in data


# The exact block matching and balanced subtree reuse adapt the V design
# in benchmarks/revisions. Runs are (old first, old stop, new start, new end).
def _record(runs, a, b, p, q):
    if a == b:
        return
    if runs and runs[-1][1] == a and runs[-1][3] == p:
        a, _, p, _ = runs.pop()
    runs.append((a, b, p, q))


def _anchors(old, a, b, data, p, q, runs, credit):
    """Peel equal ends, then try exact internal matches within one shared budget."""
    first, start = a, p
    while a < b and data.startswith(old[a][0], p, q):
        p += len(old[a][0])
        a += 1
    _record(runs, first, a, start, p)

    last, stop = b, q
    while a < b and data.endswith(old[b - 1][0], p, q):
        q -= len(old[b - 1][0])
        b -= 1

    span = q - p
    if a < b and 0 < span <= credit:
        mid = (a + b) // 2
        candidates = ((mid, (a + mid) // 2, (mid + b) // 2)
                      if b - a >= 3 else range(a, b))
        for i in candidates:
            block = old[i][0]
            if len(block) > span:
                continue
            if len(block) == span and (i == a or i == b - 1):
                continue  # Already tested at an edge.
            if credit < span:
                break
            credit -= span
            at = data.find(block, p, q)
            if at >= 0:
                end = at + len(block)
                credit = _anchors(old, a, i, data, p, at, runs, credit)
                _record(runs, i, i + 1, at, end)
                credit = _anchors(old, i + 1, b, data, end, q, runs, credit)
                break
    _record(runs, b, last, q, stop)
    return credit


def _trim(old, runs, length, minimum):
    """Absorb neighbors of tiny gaps before authorizing any partial scans."""
    kept = []
    cursor = total = 0
    for a, b, p, q in runs:
        if 0 < p - cursor < minimum:
            p += len(old[a][0])
            a += 1
        if a < b and 0 < length - q < minimum:
            b -= 1
            q -= len(old[b][0])
        if a < b:
            kept.append((a, b, p, q))
            total += q - p
            cursor = q
    return kept, total


def _fill(leaves, data, start, stop, width, scan):
    if start == stop:
        return
    size = stop - start
    count = (size + width // 2) // width
    left = start
    for i in range(1, count + 1):
        right = start + size * i // count
        raw = data[left:right]
        leaves.append((raw, scan(raw)))
        left = right


def _reduce(leaves, lo, hi, merge, prior=None, base=0, mapping=None):
    """A node holds (leaf count, summary[, left, right])."""
    size = hi - lo
    if size == 1:
        return 1, leaves[lo][1]
    if prior is not None and prior[0] > 1:
        run = mapping[base]
        # Every old leaf must map, in order, onto exactly this new interval.
        if (run is not None and prior[0] == size and base + size <= run[0]
                and base + run[1] == lo):
            return prior
        # Reuse old splits after insertions and deletions while balanced.
        cut = base + prior[2][0]
        run = mapping[cut] or mapping[cut - 1]
        mid = cut + run[1] if run is not None else lo + size // 2
        if 3 * min(mid - lo, hi - mid) >= size:
            left = _reduce(leaves, lo, mid, merge, prior[2], base, mapping)
            right = _reduce(leaves, mid, hi, merge, prior[3], cut, mapping)
            return size, merge(left[1], right[1]), left, right
    mid = lo + size // 2
    left = _reduce(leaves, lo, mid, merge)
    right = _reduce(leaves, mid, hi, merge)
    return size, merge(left[1], right[1]), left, right


def _index(data, scan, merge):
    # Start with at most 32 leaves. Keep this width across modest size changes.
    width = 1 << max(10, (len(data) - 1).bit_length() - 5)
    leaves = []
    _fill(leaves, data, 0, len(data), width, scan)
    root = _reduce(leaves, 0, len(leaves), merge)
    return _Version(data, root[1], 0, width, leaves, root)


def _update(previous, data, scan, merge):
    n = len(data)
    old = previous.leaves
    width = previous.width
    if n < 4 * width or n > 64 * width:
        return _Version(data, scan(data))

    runs = []
    _anchors(old, 0, len(old), data, 0, n, runs, 4 * n)
    runs, total = _trim(old, runs, n, width // 2)
    if 3 * total < n:
        # No callback has run yet, so abandon the index at the cost of one scan.
        return _Version(data, scan(data), -4)

    mapping = [None] * len(old)
    leaves = []
    cursor = 0
    for a, b, p, q in runs:
        _fill(leaves, data, cursor, p, width, scan)
        mapping[a:b] = [(b, len(leaves) - a)] * (b - a)
        leaves.extend(old[a:b])
        cursor = q
    _fill(leaves, data, cursor, n, width, scan)
    root = _reduce(leaves, 0, len(leaves), merge, previous.root, 0, mapping)
    return _Version(data, root[1], 0, width, leaves, root)


def _advance(previous, data, scan, merge):
    n = len(data)
    if previous is None or n < _THRESHOLD:
        return _Version(data, scan(data))
    old = previous.data
    m = len(old)
    if m < _THRESHOLD or n > 2 * m or m > 2 * n:
        return _Version(data, scan(data))
    if previous.root is not None:
        return _update(previous, data, scan, merge)

    # A pure extension needs no partition or index discovery.
    if n > m:
        if data.startswith(old):
            return _Version(data, merge(previous.answer, scan(data[m:])), 1)
        if data.endswith(old):
            return _Version(data, merge(scan(data[:-m]), previous.answer), 1)
    if previous.phase < 0:
        return _Version(data, scan(data), previous.phase + 1)
    if not _related(old, data):
        return _Version(data, scan(data), -2)
    if previous.phase == 0:
        return _Version(data, scan(data), 1)
    return _index(data, scan, merge)


class SnapshotReducer(Generic[_Summary]):
    """Reduce successive complete byte strings using exact block reuse.

    Supply pure callables satisfying merge(scan(a), scan(b)) == scan(a + b)
    in value for every pair of byte strings, including empty strings. Scan
    must accept arbitrary byte cuts. Summaries must be immutable and safe to
    share. They need no ordering, hashing or equality operation.

    Each instance holds one successful revision. Use one caller at a time.
    No edits or offsets are needed. Reuse is a heuristic for related inputs
    and costly scans. Direct scans may be faster for inexpensive operations.
    """

    __slots__ = ("_scan", "_merge", "_version", "_busy")

    def __init__(self, scan: Callable[[bytes], _Summary],
                 merge: Callable[[_Summary, _Summary], _Summary]):
        if not callable(scan) or not callable(merge):
            raise TypeError("scan and merge must be callable")
        self._scan = scan
        self._merge = merge
        self._version = None
        self._busy = False

    def clear(self) -> None:
        """Release the saved snapshot, summaries and admission history."""
        if self._busy:
            raise RuntimeError("SnapshotReducer is already in use")
        self._busy = True
        try:
            self._version = None
        finally:
            self._busy = False

    def apply(self, data: bytes) -> _Summary:
        """Return the complete summary of a plain bytes snapshot.

        A callback exception leaves the previous successful revision available.
        Callback StopIteration is converted to RuntimeError to protect map().
        """
        if self._busy:
            raise RuntimeError("SnapshotReducer is already in use")
        if type(data) is not bytes:
            raise TypeError("data must be a plain bytes object")
        if self._version is not None and data == self._version.data:
            return self._version.answer
        self._busy = True
        try:
            version = _advance(self._version, data, self._scan, self._merge)
            # All calls succeeded. Publish the entire replacement in one step.
            self._version = version
            return version.answer
        except StopIteration as exc:
            raise RuntimeError("a snapshot callback raised StopIteration") from exc
        finally:
            self._busy = False
