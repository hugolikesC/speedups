"""Supplemental cache memory references for immutable answers and string IDs."""

from collections import OrderedDict
from functools import lru_cache


_MISSING = object()


def builtin(evaluate, batches, max_entries):
    """Strict LRU using the standard library's function cache."""
    cached = lru_cache(maxsize=max_entries)(evaluate)
    yield from map(lambda ids: list(map(cached, ids)), batches)


def _serve(resolve, ids, resident, limit):
    out = []
    for key in ids:
        value = resident.get(key, _MISSING)
        if value is _MISSING:
            if len(resident) == limit:
                resident.popitem(last=False)
            value = resident[key] = resolve(key)
        else:
            resident.move_to_end(key)
        out.append(value)
    return out


def ordered(evaluate, batches, max_entries):
    """Strict LRU with explicit recent-use order."""
    resident = OrderedDict()

    def serve(ids):
        return _serve(evaluate, ids, resident, max_entries)

    yield from map(serve, batches)


def _scratch(evaluate, batches, max_entries, observe=None):
    resident = OrderedDict()

    def serve(ids):
        # Preserve incoming answers even if the LRU evicts them mid-batch.
        memo = dict(resident)

        def resolve(key):
            value = memo.get(key, _MISSING)
            if value is _MISSING:
                value = memo[key] = evaluate(key)
            return value

        out = _serve(resolve, ids, resident, max_entries)
        if observe is not None:  # Only the separate diagnostic replay uses this.
            observe(memo, resident, out)
        return out

    # serve's local scratch and caller-list references expire before the yield.
    yield from map(serve, batches)


def run(evaluate, batches, max_entries):
    """Batch-scratch track. Only the LRU survives each completed batch."""
    return _scratch(evaluate, batches, max_entries)
