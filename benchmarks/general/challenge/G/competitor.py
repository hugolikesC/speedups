"""Project slice requests through a short interval index and optional value sharing."""

from bisect import bisect_left, bisect_right
from operator import itemgetter
from struct import Struct


class _Values(dict):
    """Private to one batch. Equal records give interchangeable results."""

    __slots__ = ("convert",)

    def __missing__(self, row):
        self[row] = answer = self.convert(row)
        return answer


def _project(convert, rows, spans):
    """The spans are disjoint, so overlap alone cannot bias the sample."""
    # Inspect both ends. The tail walk stops short of the prefix even if
    # all positions come from the same span.
    a, b = spans[0]
    cut = min(b, a + 16)
    sample = list(rows[a:cut])
    for i in range(len(spans) - 1, -1, -1):
        a, b = spans[i]
        if i == 0:
            a = cut
        sample.extend(rows[max(a, b - (32 - len(sample))):b])
        if len(sample) == 32:
            break

    if len(sample) >= 8 and 4 * len(set(sample)) <= 3 * len(sample):
        values = _Values()
        values.convert = convert
        # Multi-key itemgetter builds the result tuple directly. Its unary
        # variant returns a scalar, even when that scalar is itself a tuple.
        return tuple(
            itemgetter(*rows[a:b])(values) if b - a > 1
            else (values[rows[a]],) if a < b else ()
            for a, b in spans
        )
    return tuple(tuple(map(convert, rows[a:b])) for a, b in spans)


def _cover(requests):
    """Maintain parallel sorted starts and ends. Adjacent spans stay separate."""
    starts, ends = [], []
    for a, b in requests:
        if a == b:
            continue
        if not ends or a >= ends[-1]:
            starts.append(a)
            ends.append(b)
            continue
        i = bisect_right(ends, a)
        if len(ends) - i > 32:
            # Bound list shifts. On a sorted retry only the last component
            # can overlap the next request, so this happens at most once.
            return _cover(sorted(requests))
        if b <= starts[i]:
            starts.insert(i, a)
            ends.insert(i, b)
            continue
        if a < starts[i]:
            starts[i] = a
        if b > ends[i]:
            ends[i] = b
            if i + 1 < len(ends) and starts[i + 1] < b:
                j = bisect_left(starts, b, i + 1)
                ends[i] = max(b, ends[j - 1])
                del starts[i + 1:j]
                del ends[i + 1:j]
    return starts, ends


def _bounds(a, b, n):
    lo, hi, _ = slice(a, b).indices(n)
    return lo, max(lo, hi)


def competitor(payload):
    """Return complete projected tuples in the original request order."""
    kind, rows, requests = payload
    if kind == "tabs":
        convert = str.expandtabs
    elif kind == "packets":
        convert = Struct("<IhhhH").unpack
    elif kind == "ink":
        convert = int.bit_count
    else:
        raise ValueError(kind)
    return map_slices(convert, rows, requests)


def map_slices(convert, rows, requests):
    """Batch pure conversions over immutable, hashable, interchangeable rows."""
    n, count = len(rows), len(requests)
    if not n or not count:
        return ((),) * count
    ordered = True
    previous = 0
    for a, b in requests:
        if a is None or b is None or a < 0 or a > b or b > n:
            requests = tuple(_bounds(x, y, n) for x, y in requests)
            ordered = False
            break
        if a < previous:
            ordered = False
        previous = b
    if ordered:
        return _project(convert, rows, requests)

    starts, ends = _cover(requests)
    if not starts:
        return ((),) * count
    if len(starts) == count:
        return _project(convert, rows, requests)

    blocks = _project(convert, rows, tuple(zip(starts, ends)))
    if len(blocks) == 1:
        base, block = starts[0], blocks[0]
        return tuple(block[a - base:b - base] for a, b in requests)

    answers = []
    for a, b in requests:
        if a == b:
            answers.append(())
            continue
        i = bisect_right(starts, a) - 1
        base = starts[i]
        answers.append(blocks[i][a - base:b - base])
    return tuple(answers)
