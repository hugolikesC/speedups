"""Keep callback attributes away from the benchmark's accounting wrapper."""
from functools import cache, partial


def cached(fn, items, key=None):
    if key is None:
        # A fresh partial forwards calls without inheriting fn.__dict__.
        # cache(fn) itself could copy attributes shadowing cache_info.
        lookup = cache(partial(fn))
        out = list(map(lookup, items))
        if len(out) != len(items):
            raise RuntimeError("callback raised StopIteration")
    else:
        @cache
        def lookup(k):
            return fn(current)

        out = []
        for current in items:
            out.append(lookup(key(current)))
    calls = lookup.cache_info().misses
    lookup.cache_clear()
    return out, calls
