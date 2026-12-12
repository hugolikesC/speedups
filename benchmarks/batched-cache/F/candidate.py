"""Batch scratch with a standard LRU cache at every boundary."""

from functools import lru_cache
from itertools import islice
from sys import maxsize
from time import perf_counter_ns as clock

_EMPTY = object()


def _scratch(evaluate, cache, k, ids, values):
    """Here values contains all distinct IDs in first-appearance order."""
    tail = list(islice(dict.fromkeys(reversed(ids)), k))

    # Only these first K distinct requests can hit the incoming cache.
    for key in islice(values, k):
        values[key] = cache(key)

    # Promote the overlap before inserting any new tail keys. Otherwise
    # restoring the final order could evict and recompute a shared value.
    for key in tail:
        if values[key] is not _EMPTY:
            cache(key)
    for key in reversed(tail):
        values[key] = cache(key)

    # A middle-only key must have missed on first use and cannot survive.
    for key, value in values.items():
        if value is _EMPTY:
            values[key] = evaluate(key)
    return list(map(values.__getitem__, ids))


def _overhead(n, k):
    # A rough time allowance in ns for building and reading the scratch table.
    return 1000 + 55 * (n + k)


def run(evaluate, batches, max_entries):
    """Return a single pass of ordered result lists, starting with a cold LRU."""
    k = min(max_entries, maxsize)
    cache = lru_cache(maxsize=k)(evaluate)
    # Decorator metadata can shadow the cache_info attribute on an instance.
    stats = type(cache).cache_info
    short = k + 1
    plans = {}

    def choose(ids, cost):
        # Even a promising past layout can be followed by a page of new IDs.
        values = dict.fromkeys(ids, _EMPTY)
        n, d = len(ids), len(values)
        if d > k and (n - d) * cost > _overhead(n, k):
            return _scratch(evaluate, cache, k, ids, values)
        return list(map(cache, ids))

    def calibrate(ids, n, group):
        # Use real output for calibration. A long batch can benefit immediately
        # by treating a prefix and the remainder as consecutive LRU runs.
        probe = ids[:4 * k] if n >= 8 * k else ids
        m = len(probe)
        before = stats(cache).misses
        start = clock()
        out = list(map(cache, probe))
        elapsed = clock() - start
        cost = 0
        if elapsed > 130 * m:
            misses = stats(cache).misses - before
            if misses > k:
                distinct = len(set(probe))
                # Each miss beyond the distinct count was a repeated miss.
                saved = max(0, misses - distinct) * elapsed // misses
                if saved > _overhead(m, k) or (m < n and distinct == m):
                    cost = elapsed // misses
        plans[group] = [cost, 15 if cost else 7]
        if m < n:
            if cost:
                out.extend(choose(ids[m:], cost))
            else:
                out.extend(map(cache, islice(ids, m, None)))
        return out

    def serve(ids):
        n = len(ids)
        if n <= short:  # A repeat cannot be separated by K other IDs.
            if n < 8:
                return [cache(key) for key in ids]
            return list(map(cache, ids))

        group = n.bit_length()
        plan = plans.get(group)
        if not plan or not plan[1]:
            return calibrate(ids, n, group)
        plan[1] -= 1
        if plan[0]:
            return choose(ids, plan[0])
        return list(map(cache, ids))

    # No batch or result list lives in the iterator's own state.
    return map(serve, batches)
