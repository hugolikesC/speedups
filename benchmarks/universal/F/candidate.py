"""Exact reuse within one ordered batch of pure calls."""
from collections import defaultdict
from itertools import filterfalse, groupby, islice
from operator import eq, itemgetter
from time import perf_counter_ns as clock


class _Memo(dict):
    """For unprojected inputs the missing key is the original item."""

    __slots__ = ("fn",)

    def __missing__(self, item):
        value = self.fn(item)
        self[item] = value
        return value


def _direct(fn, items, out, calls):
    """Keep the completed prefix. A comprehension propagates StopIteration."""
    i = len(out)
    tail = iter(items)
    next(islice(tail, i - 1, i))  # Skip the nonempty prefix once.
    result = [fn(x) for x in tail]
    result[:0] = out
    return result, calls + len(items) - i


def _replay(fn, items, key, out, keys, seen):
    """Find a possible lag. Return whether a previous anchor was found."""
    i = len(out)
    # Include the anchor itself as a sentinel. Failed list.index searches
    # can otherwise ask arbitrary keys for a string representation.
    prior = keys.index(keys[i - 1], max(0, i - 4097), i)
    if prior == i - 1:
        return False
    lag = i - 1 - prior
    cycle = out[-lag:]
    if key is not None:
        pattern = keys[-lag:]
    copies = max(1, 16 // lag)
    n = len(items)
    while i < n:
        size = min(n - i, lag * copies)
        if key is None:
            # Slices may overlap. Each match reduces to an earlier answer
            # by repeatedly stepping back one lag.
            if items[i-lag:i-lag+size] != items[i:i+size]:
                if copies == 1 or lag * copies <= 16:
                    break
                copies = max(1, copies // 8)
                continue
        else:
            # append returns None, so filterfalse records and forwards each
            # projection. all stops exactly at the first mismatch.
            probe = []
            actual = filterfalse(probe.append, map(key, items[i:i+size]))
            if not all(map(eq, pattern * copies, actual)):
                matched = len(probe) - 1
                out.extend((cycle * copies)[:matched])
                k = probe[-1]
                if k not in seen:
                    seen[k] = fn(items[i + matched])
                out.append(seen[k])
                return True
        values = cycle * copies
        out.extend(values if size == len(values) else values[:size])
        i += size
        copies = min(max(1, 4096 // lag), copies * 8)
    return True


def _groups(fn, items, key, out, seen):
    """Resolve a run's representative before inspecting the rest of it."""
    short = previous = 0
    for k, group in groupby(islice(items, len(out), None), key):
        item = next(group)
        if k not in seen:
            seen[k] = fn(item)
        value = seen[k]
        if short == 3:
            # groupby already projected this representative. Finish it.
            out.append(value)
            return
        width = 1 + len(list(group))
        out.extend([value] * width)
        short = short + 1 if width < 9 else 0
        if key is None and width == previous and width >= 12:
            # Repeated widths suggest a stride. Check each entire block.
            for i in range(len(out), len(items), width):
                item = items[i]
                value = seen[item]
                end = min(i + width, len(items))
                if [item] * (end - i) != items[i:end]:
                    out.append(value)
                    break
                out.extend([value] * (end - i))
            return
        previous = width


def _lookup(seen, block):
    # itemgetter evaluates left to right and returns a scalar for one key.
    if len(block) == 1:
        return (seen[block[0]],)
    return itemgetter(*block)(seen)


def _cache(fn, items, key, out, seen, extra, cost):
    """Use bounded lookup blocks and abandon costly or sparse reuse."""
    i, n = len(out), len(items)
    if key is not None:
        # On a miss the factory runs synchronously after the assignment
        # below, with the original item available even for unhashable rows.
        seen = defaultdict(lambda: fn(current), seen)
    width = 80 if cost < 350 else 512
    while i < n:
        before = len(seen)
        end = min(i + width, n)
        block = items[i:end]
        start = clock()
        if key is None:
            out.extend(_lookup(seen, block))
        else:
            out.extend([seen[key(current := x)] for x in block])
        if end < n:
            slow = clock() - start > len(block) * (2 * cost + 300)
            sparse = 5 * (len(seen) - before) > 4 * len(block)
            if slow or (cost < 475 and sparse):
                return _direct(fn, items, out, len(seen) + extra)
        i, width = end, 512
    return out, len(seen) + extra


def _seek(fn, items, key, out, seen, keys, extra, cost):
    """Check for longer periods at widening intervals of completed work."""
    i, n = len(out), len(items)
    limit = min(4096 if key is None else 320, n // 3 + 1)
    if key is None and cost < 290:
        # Direct work avoids hashing an apparently novel stream. Build a
        # table from already paid-for results only after a recurrence.
        calls = len(seen) + extra
        while i < limit:
            end = min(limit, i * 4)
            out.extend([fn(x) for x in items[i:end]])
            calls += end - i
            if _replay(fn, items, None, out, items, seen):
                if len(out) == n:
                    return out, calls
                start = max(0, end - 512)
                seen.update(zip(items[start:end], out[start:end]))
                return _cache(fn, items, None, out, seen, calls - len(seen), cost)
            i = end
        return _direct(fn, items, out, calls)

    while i < limit:
        end = min(limit, i * 4, i + 512)
        before = len(seen)
        block = items[i:end]
        start = clock()
        if key is None:
            out.extend(_lookup(seen, block))
        else:
            for x in block:
                k = key(x)
                keys.append(k)
                if k not in seen:
                    seen[k] = fn(x)
                out.append(seen[k])
        if clock() - start > (2 * cost + 350) * len(block):
            return _direct(fn, items, out, len(seen) + extra)
        new = len(seen) - before
        if new < len(block):
            if _replay(fn, items, key, out, keys, seen):
                break
            if 8 * new < 7 * len(block):
                break
        if key is not None and cost < 255:
            return _direct(fn, items, out, len(seen) + extra)
        i = end
    else:
        if cost < (725 if key is None else 490):
            return _direct(fn, items, out, len(seen) + extra)
    return _cache(fn, items, key, out, seen, extra, cost)


def run(fn, items, key=None):
    """Return the ordered list of answers and the actual number of fn calls.

    Equal stable keys must imply interchangeable, safely shareable answers.
    A supplied key is a pure total projection. All choices are batch-local.
    """
    n = len(items)
    if n < 20:
        return [fn(x) for x in items], n

    first = items[0]
    start = clock()
    initial = fn(first)
    cost = clock() - start
    if n < 96 and cost < 370:
        return _direct(fn, items, [initial], 1)

    # All timing thresholds are approximate nanoseconds, never evidence of
    # equality. Each timed call contributes a real answer in input order.
    p = 16
    if key is None and first == items[1] and items[:p] == [first] * p:
        if items == [first] * n:
            return [initial] * n, 1
    if cost < 400:
        start = clock()
        out = [fn(x) for x in items[1:p]]
        cost = (clock() - start) // (p - 1)
        out.insert(0, initial)
        if cost < (60 if key is None else 85):
            if key is None and cost >= 35 and n >= 320 and items[p-1] in items[:p-1]:
                _replay(fn, items, None, out, items, None)
                if len(out) == n:
                    return out, p
            return _direct(fn, items, out, p)
        start = clock()
        keys = items if key is None else list(map(key, items[:p]))
        seen = _Memo(zip(keys[:p], out))
        overhead = (clock() - start) // p
        extra = p - len(seen)
    else:
        # Start caching immediately for a costly first result. Use a median
        # of later misses and discount approximate timer and loop overhead.
        keys = items if key is None else [key(first)]
        seen = _Memo()
        seen[keys[0]] = initial
        out, costs = [initial], []
        start = clock()
        for x in items[1:p]:
            if key is None:
                k = x
            else:
                k = key(x)
                keys.append(k)
            if k not in seen:
                t = clock()
                value = fn(x)
                costs.append(clock() - t)
                seen[k] = value
            out.append(seen[k])
        overhead = (clock() - start - sum(costs)) // (p - 1) - 110
        if costs:
            cost = max(0, sorted(costs)[len(costs) // 2] - 48)
        extra = 0

    # While caching, the call count is table size plus the number of
    # previous real calls that added no new entry to the current table.
    seen.fn = fn
    unique = len(seen)
    if unique == 1:
        _groups(fn, items, key, out, seen)
    elif unique < p:
        _replay(fn, items, key, out, keys, seen)
    if len(out) == n:
        return out, len(seen) + extra
    if len(out) >= p + 8:
        if cost < (71 if key is None else 108):
            return _direct(fn, items, out, len(seen) + extra)
        return _cache(fn, items, key, out, seen, extra, cost)

    budget = max(125, cost * 0.46) if key is None else max(160, cost * 0.72)
    cheap = cost < (80 if key is None else 145)
    if overhead > budget or (cheap and unique > 10):
        return _direct(fn, items, out, len(seen) + extra)
    if len(out) > p or unique <= 10:
        return _cache(fn, items, key, out, seen, extra, cost)
    return _seek(fn, items, key, out, seen, keys, extra, cost)
