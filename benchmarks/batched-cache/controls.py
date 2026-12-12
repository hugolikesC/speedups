"""Small controls for recurring, pure computations on complete request lists."""
from collections import OrderedDict
from functools import lru_cache
from itertools import islice


def direct(evaluate, batches, max_entries):
    for batch in batches:
        yield list(map(evaluate, batch))


def lru(evaluate, batches, max_entries):
    """A C-backed LRU on CPython. Decorate once per whole stream."""
    cached = lru_cache(maxsize=max_entries)(evaluate)
    for batch in batches:
        yield list(map(cached, batch))


def ordered(evaluate, batches, max_entries):
    """A conventional explicit LRU with compulsory admission."""
    cache = OrderedDict()
    absent = object()
    for batch in batches:
        out = []
        for key in batch:
            value = cache.get(key, absent)
            if value is absent:
                value = evaluate(key)
                if len(cache) >= max_entries:
                    cache.popitem(last=False)
                cache[key] = value
            else:
                cache.move_to_end(key)
            out.append(value)
        yield out


def scratch(evaluate, batches, max_entries):
    """Keep all the answers touched in this batch until its last request."""
    cache = {}
    absent = object()
    for batch in batches:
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
        yield out


CONTROLS = dict(direct=direct, lru=lru, ordered=ordered, scratch=scratch)
