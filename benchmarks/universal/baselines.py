"""Fixed approaches with the same single-batch interface as the candidates."""
from __future__ import annotations

from functools import cache
from speedups.adaptive import AdaptiveMap


def _check(out, n):
    if len(out) != n:
        raise RuntimeError("callback raised StopIteration")


def direct(fn, items, key=None):
    out = list(map(fn, items))
    _check(out, len(items))
    return out, len(items)


def grouped(fn, items, key=None):
    if key is None:
        values = dict.fromkeys(items)
        for k in values:
            values[k] = fn(k)
        return list(map(values.__getitem__, items)), len(values)
    keys = [key(x) for x in items]
    values = {}
    for k, x in zip(keys, items):
        values.setdefault(k, x)
    for k, x in values.items():
        values[k] = fn(x)
    return list(map(values.__getitem__, keys)), len(values)


def cached(fn, items, key=None):
    if key is None:
        lookup = cache(fn)
        out = list(map(lookup, items))
        _check(out, len(items))
    else:
        # Each miss calls fn on the current original record. A hit can
        # share that answer because key equality implies equivalence.
        @cache
        def lookup(k):
            return fn(current)

        out = []
        for current in items:
            out.append(lookup(key(current)))
    calls = lookup.cache_info().misses
    lookup.cache_clear()
    return out, calls


class _Once(dict):
    __slots__ = ("fn",)

    def __missing__(self, item):
        self[item] = result = self.fn(item)
        return result


def onepass(fn, items, key=None):
    if key is None:
        seen = _Once()
        seen.fn = fn
        out = list(map(seen.__getitem__, items))
        _check(out, len(items))
    else:
        seen = {}
        missing = object()
        get = seen.get
        out = []
        for item in items:
            k = key(item)
            result = get(k, missing)
            if result is missing:
                result = seen[k] = fn(item)
            out.append(result)
    return out, len(seen)


def adaptive(fn, items, key=None):
    evaluate = AdaptiveMap(fn, key=key)
    out = evaluate(items)
    return out, evaluate.last.evaluations


FIXED = {"direct": direct, "grouped": grouped, "cached": cached, "onepass": onepass}
