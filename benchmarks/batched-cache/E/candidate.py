"""Exact equal-slot caching with lookahead restricted to the current batch."""
from collections import OrderedDict


_MISS = object()


class _Policy:
    __slots__ = ("evaluate", "limit", "resident", "pending")

    def __init__(self, evaluate, limit):
        self.evaluate = evaluate
        self.limit = limit
        # These two containers share one capacity. Only resident survives
        # with entries at a boundary, ordered from oldest to newest.
        self.resident = OrderedDict()
        self.pending = {}

    def __call__(self, batch):
        n = len(batch)
        if not n:
            return []

        cache = self.resident
        limit = self.limit
        evaluate = self.evaluate
        if n == 1:
            key = batch[0]
            value = cache.get(key, _MISS)
            if value is _MISS:
                if len(cache) == limit:
                    cache.popitem(last=False)
                value = cache[key] = evaluate(key)
            else:
                cache.move_to_end(key)
            return [value]

        # Short batches fit even if all their IDs differ. In longer ones,
        # insertion order here is newest to oldest by final occurrence.
        first = None if n <= limit else dict.fromkeys(reversed(batch))
        if first is None or len(first) <= limit:
            if first and first.keys() <= cache.keys():
                out = list(map(cache.__getitem__, batch))
                for key in reversed(first):
                    cache.move_to_end(key)
                return out
            return self._fit(batch)

        # Every ID occurs once and the incoming cache has none of them.
        # Ordinary eviction is already optimal and needs no position table.
        if len(first) == n and cache.keys().isdisjoint(first):
            out = []
            for key in batch:
                if len(cache) == limit:
                    cache.popitem(last=False)
                cache[key] = evaluate(key)
                out.append(cache[key])
            return out

        # Reuse the distinct-ID dictionary to build next-use links.
        after = [None] * n
        for i in range(n - 1, -1, -1):
            key = batch[i]
            after[i] = first[key]
            first[key] = i

        size = len(cache)
        pending = self.pending
        if size:
            for key in first.keys() & cache.keys():
                pending[first[key]] = cache.pop(key)

        # A result with a future use is stored under its next position.
        # The other residents have no remaining request in this batch.
        out = []
        take = pending.pop
        upper = n
        for i, key in enumerate(batch):
            value = take(i, _MISS)
            if value is _MISS:
                if size < limit:
                    size += 1
                elif cache:
                    cache.popitem(last=False)
                else:
                    # The last maximum remains an upper bound after removal.
                    # A later insertion beyond it gives the new maximum free.
                    if upper not in pending:
                        upper = max(pending)
                    del pending[upper]
                value = evaluate(key)
            j = after[i]
            if j is None:
                cache[key] = value
            else:
                pending[j] = value
                if j > upper:
                    upper = j
            out.append(value)
        return out

    def _fit(self, batch):
        """All requested IDs fit. Reserve them once, at the first eviction."""
        cache = self.resident
        get, promote = cache.get, cache.move_to_end
        limit, evaluate = self.limit, self.evaluate
        reserved = False
        out = []
        for i, key in enumerate(batch):
            value = get(key, _MISS)
            if value is _MISS:
                if len(cache) == limit:
                    if not reserved:
                        # Earlier requests are already newer than untouched
                        # IDs. Move future hits behind those untouched IDs too.
                        for j in range(i + 1, len(batch)):
                            other = batch[j]
                            if other in cache:
                                promote(other)
                        reserved = True
                    cache.popitem(last=False)
                value = cache[key] = evaluate(key)
            else:
                promote(key)
            out.append(value)
        return out


def run(evaluate, batches, max_entries):
    """Return one fresh list per batch. Only the cache persists across calls."""
    if type(max_entries) is not int or max_entries < 1:
        raise ValueError("max_entries must be a positive integer")
    return map(_Policy(evaluate, max_entries), batches)
