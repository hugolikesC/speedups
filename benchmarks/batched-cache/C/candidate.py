"""Batch scratch with the exact ordered LRU contents at every boundary."""

from itertools import islice
from operator import itemgetter


def run(evaluate, batches, max_entries):
    """Yield fresh lists for a pure evaluator of plain string IDs.

    Evaluate each distinct ID absent on entry exactly once per batch.
    Calls may occur out of order. Output always follows request order.
    """
    if type(max_entries) is not int or max_entries < 1:
        raise ValueError("max_entries must be a positive integer")

    cache = {}
    newest_first = False
    missing = object()

    def serve(ids):
        nonlocal cache, newest_first
        n = len(ids)
        if not n:
            return []

        # On short batches keep the oldest ID first. Only a change of
        # orientation requires a copy. Delay eviction until the last read.
        if n <= 32 or n <= len(cache):
            if newest_first:
                cache = dict(reversed(cache.items()))
                newest_first = False
            name = ids[0]
            if n == 1 or (name == ids[-1] and ids.count(name) == n):
                value = cache.pop(name, missing)
                if value is missing:
                    value = evaluate(name)
                    if len(cache) == max_entries:
                        del cache[next(iter(cache))]
                cache[name] = value
                return [value] * n

            out = []
            for name in ids:
                value = cache.pop(name, missing)
                if value is missing:
                    value = evaluate(name)
                cache[name] = value
                out.append(value)
            excess = len(cache) - max_entries
            if excess == 1:
                del cache[next(iter(cache))]
            elif excess > 1:
                for name in list(islice(cache, excess)):
                    del cache[name]
            return out

        # First insertion in a reverse scan ranks IDs by last occurrence.
        # Updating an existing key fills its answer without changing its rank.
        recent = dict.fromkeys(reversed(ids), missing)
        touched = len(recent)
        if newest_first or touched >= max_entries:
            recent.update(cache)
        else:
            recent.update(reversed(cache.items()))

        # A union of unchanged size means that every request hit.
        if len(recent) > len(cache):
            for name, value in recent.items():
                if value is missing:
                    recent[name] = evaluate(name)
        if touched == 1:
            out = [recent[ids[0]]] * n
        else:
            out = list(itemgetter(*ids)(recent))

        # Keep the newest prefix. Copy it only when dropping the tail
        # individually would take more operations than copying the prefix.
        excess = len(recent) - max_entries
        if excess > max_entries:
            cache = dict(islice(recent.items(), max_entries))
        else:
            if excess > 0:
                for _ in range(excess):
                    recent.popitem()
            cache = recent
        newest_first = True
        return out

    # No batch or output list remains in the per-batch frame after return.
    return map(serve, batches)
