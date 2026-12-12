"""Scratch eviction with a short-lived frame for each caller-owned result."""
from itertools import islice


def run(evaluate, batches, max_entries):
    """Yield fresh lists without keeping a local reference to the last list."""
    cache = {}
    absent = object()

    def serve(batch):
        nonlocal cache
        out = []
        for key in batch:
            value = cache.pop(key, absent)
            if value is absent:
                value = evaluate(key)
            cache[key] = value
            out.append(value)
        if len(cache) > max_entries:
            recent = list(islice(reversed(cache), max_entries))
            cache = {key: cache[key] for key in reversed(recent)}
            del recent
        return out

    yield from map(serve, batches)
