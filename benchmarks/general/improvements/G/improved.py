"""Share work on complete windows, overlapping positions and repeated values."""

from operator import itemgetter
from struct import Struct


class _Values(dict):
    __slots__ = ("convert",)

    def __missing__(self, key):
        result = self.convert(key)
        self[key] = result
        return result


def _repetitive(rows, intervals):
    """Keep positive edge tests, then check an unsampled interior."""
    a, b = intervals[0][:2]
    head = min(a + 16, b)
    sample = list(rows[a:head])
    for i in range(len(intervals) - 1, -1, -1):
        lo, hi = intervals[i][:2]
        tail = max(lo if i else head, hi - (32 - len(sample)))
        sample.extend(rows[tail:hi])
        if len(sample) == 32:
            break
    if len(sample) >= 8 and 4 * len(set(sample)) <= 3 * len(sample):
        return True
    if len(sample) < 32:
        return False

    # Positions after span i were all sampled. Within i the suffix starts
    # at tail. Choose the middle span of the remaining span index range.
    j = (i + 1) // 2
    lo, hi = intervals[j][:2]
    if j == 0:
        lo = head
    if j == i:
        hi = tail
    if hi - lo < 8:
        return False
    interior = rows[lo:hi:(hi - lo + 15) // 16]
    return 4 * len(set(interior)) <= 3 * len(interior)


def _convert(convert, rows, spans, layout):
    """Each span starts with two bounds. The remaining metadata is ignored."""
    if _repetitive(rows, spans):
        values = _Values()
        values.convert = convert
        for span in spans:
            a, b = span[:2]
            if b - a == 1:
                yield (values[rows[a]],)
            else:
                yield itemgetter(*rows[a:b])(values)
    elif layout is not None:
        # All valid records have exactly the decoder's fixed width.
        for span in spans:
            a, b = span[:2]
            yield tuple(layout.iter_unpack(b"".join(rows[a:b])))
    else:
        for span in spans:
            a, b = span[:2]
            yield tuple(map(convert, rows[a:b]))


def _normalize(requests, n):
    result = []
    for a, b in requests:
        lo, hi, _ = slice(a, b).indices(n)
        result.append((lo, hi) if lo < hi else (0, 0))
    return tuple(result)


def _components(order):
    """Group distinct nonempty intervals and retain their index ranges."""
    groups = []
    start, stop = order[0]
    i = 0
    for j, (a, b) in enumerate(order):
        if a >= stop:
            groups.append((start, stop, i, j))
            start, stop, i = a, b, j
        elif b > stop:
            stop = b
    groups.append((start, stop, i, len(order)))
    return groups


def map_windows(convert, rows, requests, layout=None):
    """Pure conversion with immutable, interchangeable rows and replies.

    If supplied, layout is a Struct for records of exactly layout.size
    bytes and convert is its unpack method.
    """
    n, count = len(rows), len(requests)
    if not n or not count:
        return ((),) * count

    ordered = True
    previous = 0
    for pair in requests:
        a, b = pair
        if (type(pair) is not tuple or type(a) is not int or type(b) is not int
                or not 0 <= a < b <= n):
            requests = _normalize(requests, n)
            ordered = False
            break
        if a < previous:
            ordered = False
        previous = b
    if ordered:
        return tuple(_convert(convert, rows, requests, layout))

    # A single insertion-ordered dictionary is the work list and answer table.
    results = dict.fromkeys(requests)
    results.pop((0, 0), None)
    if not results:
        return ((),) * count
    order = sorted(results)
    spans = _components(order)
    if len(spans) == count:
        # Disjoint requests received out of order still need no scatter.
        return tuple(_convert(convert, rows, requests, layout))
    for (start, stop, i, j), block in zip(spans, _convert(convert, rows, spans, layout)):
        if j == i + 1:
            results[order[i]] = block
        else:
            for key in order[i:j]:
                a, b = key
                results[key] = block[a - start:b - start]
        del block

    if len(results) == count:
        return tuple(results.values())
    results[0, 0] = ()
    return itemgetter(*requests)(results)


def improved(payload):
    kind, rows, requests = payload
    if kind == "tabs":
        return map_windows(str.expandtabs, rows, requests)
    if kind == "ink":
        return map_windows(int.bit_count, rows, requests)
    if kind == "packets":
        layout = Struct("<IhhhH")
        return map_windows(layout.unpack, rows, requests, layout)
    raise ValueError(kind)
