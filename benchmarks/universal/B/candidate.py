"""Group equal keys and emit answers online, with a direct path for cheap work."""

from collections import defaultdict
from itertools import islice
from time import perf_counter_ns


class _Answers(dict):
    """Without a projection the missing key is the original item."""

    __slots__ = ("fn",)

    def __missing__(self, item):
        value = self.fn(item)
        self[item] = value
        return value


def run(fn, items, key=None):
    """Return ordered immutable answers to a pure callback and its actual call count.

    items is an exact list. Each key must be stable and hashable. Equal keys
    must guarantee interchangeable answers, including when the answer is None.
    """
    n = len(items)
    if n < 8:
        return [fn(x) for x in items], n

    # Estimate the cost of two calls in ns. Every timed result is used.
    # Avoid two extra potential duplicates when the first call is costly.
    it = iter(items)
    start = perf_counter_ns()
    first = fn(next(it))
    work = perf_counter_ns() - start
    if work >= 2500:
        out = [first]
        work *= 2
    else:
        start = perf_counter_ns()
        second = fn(next(it))
        third = fn(next(it))
        work = perf_counter_ns() - start
        out = [first, second, third]
        if work < (220 if key is None else 275):
            tail = [fn(x) for x in it]
            tail[:0] = out
            return tail, n

    # Seed only successful positions. Duplicate calls in this short prefix
    # remain part of the count even when their entries collapse into one.
    seen = items[:len(out)]
    if key is None:
        table = _Answers(zip(seen, out))
        table.fn = fn
        lookup = table.__getitem__
    else:
        # The comprehension binds current before lookup. A miss sees the
        # original item even when it is unhashable or differs from the key.
        table = defaultdict(lambda call=fn: call(current), zip(map(key, seen), out))
    extra = len(out) - len(table)

    # Look for costs such as a slow projection in the first 16 positions.
    # Limit block lengths so that later changes can also trigger a fallback.
    stop = n if n < 64 else 16
    trial = n // 2 + 16
    while True:
        count = stop - len(out)
        block = it if stop == n else islice(it, count)
        start = perf_counter_ns()
        if key is None:
            out.extend(map(lookup, block))
            # map can mistake StopIteration from a callback for exhaustion.
            if len(out) != stop:
                raise RuntimeError("callback raised StopIteration")
        else:
            out.extend([table[key(current := x)] for x in block])

        calls = len(table) + extra
        if stop == n:
            return out, calls
        elapsed = perf_counter_ns() - start
        if elapsed > count * (work + 220):
            break
        if stop == 16 and len(table) >= 5:
            # Hash concentration can turn off reuse. Only dictionary
            # equality can turn a lookup into a hit.
            if 4 * len(set(map(hash, table))) < 3 * len(table):
                break
        if len(table) == stop:
            # Read a little beyond halfway to catch repeated halves.
            if stop >= trial:
                break
            stop = min(trial, stop + 1024)
        else:
            stop = min(n, stop + 4096)

    out.extend(map(fn, it))
    if len(out) != n:
        raise RuntimeError("callback raised StopIteration")
    return out, calls + (n - stop)
