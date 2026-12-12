"""Count documents containing both query terms in a local inverted index.

Posting lists are strictly increasing tuples of nonnegative local IDs.
"""

from bisect import bisect_left
from functools import partial
from operator import itemgetter
from random import Random

_BLOCK = 512
_SECTIONS = 96
_SECTION_SIZE = 1024
_WINDOW = 4096
_PROBES = 24


def _lists(index, left, right):
    a, b = index[left], index[right]
    for ids in (a, b):
        if ids and (ids[0] < 0 or ids[-1] >= _SECTIONS * _SECTION_SIZE):
            raise ValueError("document ID outside the local index")
    if not a or not b or a[-1] < b[0] or b[-1] < a[0]:
        return (), ()
    return (a, b) if len(a) <= len(b) else (b, a)


def _count_hits(flags, ids):
    # itemgetter returns a scalar for a single argument.
    if len(ids) == 1:
        return flags[ids[0]]
    return sum(itemgetter(*ids)(flags))


def direct(index, left, right):
    """Mark one posting list and gather bytes for the other in native code."""
    a, b = _lists(index, left, right)
    if not a:
        return 0
    flags = bytearray(max(a[-1], b[-1]) + 1)
    for doc in a:
        flags[doc] = 1
    return _count_hits(flags, b)


def marks(index, left, right):
    """Build a fresh membership table and gather in bounded groups."""
    a, b = _lists(index, left, right)
    if not a:
        return 0
    # Local document IDs bound this allocation to 96 KiB.
    flags = bytearray(max(a[-1], b[-1]) + 1)
    for i in range(0, len(a), _BLOCK):
        for doc in a[i:i + _BLOCK]:
            flags[doc] = 1
        yield None
    answer = 0
    for j in range(0, len(b), _BLOCK):
        answer += _count_hits(flags, b[j:j + _BLOCK])
        yield None
    return answer


def seek(index, left, right):
    """Advance the smaller document ID to the other list's current ID."""
    a, b = _lists(index, left, right)
    n, m = len(a), len(b)
    i = j = answer = 0
    while i < n and j < m:
        for _ in range(_PROBES):
            if i == n or j == m:
                return answer
            u, v = a[i], b[j]
            if u < v:
                i += 1
                if i < n and a[i] < v:
                    i = bisect_left(a, v, i + 1, min(n, i + 1 + _WINDOW))
            elif v < u:
                j += 1
                if j < m and b[j] < u:
                    j = bisect_left(b, u, j + 1, min(m, j + 1 + _WINDOW))
            else:
                i += 1
                j += 1
                answer += 1
        yield None
    return answer


def _postings(rng, overlap):
    """Generate sorted postings for terms appearing in successive sections."""
    a, b = [], []
    size = 121
    for section in range(_SECTIONS):
        doc = section * _SECTION_SIZE + 1
        shared = int(overlap * (0.20 + rng.random() * 0.45))
        middle = [1, 2] * (overlap - shared) + [3] * shared
        for i in range(len(middle) - 1, 0, -1):
            j = int(rng.random() * (i + 1))
            middle[i], middle[j] = middle[j], middle[i]
        flank = size - overlap
        for flag in [1] * flank + middle + [2] * flank:
            doc += 1 + int(4 * rng.random())
            if flag & 1:
                a.append(doc)
            if flag & 2:
                b.append(doc)
    return tuple(a), tuple(b)


def _source(seed):
    """An existing inverted index and three pairs of terms to look up."""
    rng = Random(repr(seed))
    queries = (
        ("i-invoices", "invoice", "subtotal", 121),
        ("i-manuals", "warranty", "recipe", 3),
        ("i-revisions", "edition", "errata", 20),
    )
    index = {}
    for _, left, right, overlap in queries:
        index[left], index[right] = _postings(rng, overlap)
    return index, tuple((name, left, right) for name, left, right, _ in queries)


def cases(seed):
    """Yield three two-term document-count queries on the same index."""
    index, queries = _source(seed)
    for name, left, right in queries:
        args = index, left, right
        yield name, partial(direct, *args), {
            "marks": partial(marks, *args),
            "seek": partial(seek, *args),
        }
