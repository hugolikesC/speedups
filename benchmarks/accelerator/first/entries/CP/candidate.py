"""Choose reuse independently for source keys and actual intermediate scores."""

from collections import defaultdict
from heapq import nlargest
from operator import itemgetter


class _Lookup(dict):
    def __init__(self, compute):
        self.compute = compute

    def __missing__(self, key):
        result = self[key] = self.compute(key)
        return result


def _expand(order, table):
    if len(order) == 1:
        return (table[order[0]],)
    return itemgetter(*order)(table)


def _basis(values):
    """Skip full grouping when a bounded sample contains no repeats."""
    n = len(values)
    if n < 8:
        return None
    if values[0] == values[-1] and values.count(values[0]) == n:
        return (values[0],)
    if n > 64:
        probe = values[:16] + values[16::n // 32]
        if len(set(probe)) == len(probe):
            return None
    keys = dict.fromkeys(values)
    return keys if 4 * len(keys) <= 3 * n else None


def _overlap(values, old):
    n = len(values)
    return ((values[n // 6] in old) + (values[n // 2] in old) +
            (values[5 * n // 6] in old)) >= 2


def _second(post, raw, cache):
    if cache and _overlap(raw, cache):
        return _expand(raw, cache), cache
    keys = _basis(raw)
    if keys is None:
        return tuple(map(post, raw)), None
    cache = _Lookup(post)
    cache.update(zip(keys, map(post, keys)))
    if len(keys) == 1:
        return (cache[raw[0]],) * len(raw), cache
    return _expand(raw, cache), cache


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == len(values):
        return tuple(range(k))
    ids = range(len(values))
    if k * 8 < len(values):
        return tuple(nlargest(k, ids, key=values.__getitem__))
    return tuple(sorted(ids, key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    if len(frames) == 1 and len(frames[0][1]) < 16:
        changes, items = frames[0]
        if fields:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        return (_rank(values, k) if k else values,)

    answers = []
    previous = old_values = sources = users = posts = None

    def tracked(key):
        def read(name):
            users[name].add(key)
            return fields[name]
        return score(key, read)

    def missing(key):
        if users is not None:
            raw = tracked(key)
        elif fields:
            raw = score(key, fields.__getitem__)
        else:
            raw = score(key)
        return post(raw) if posts is None else posts[raw]

    for changes, items in frames:
        dirty = ()
        if changes:
            dirty = tuple(name for name, v in changes if fields[name] != v)
            fields.update(changes)
        same = items == previous
        if same and not dirty:
            answers.append(answers[-1])
            continue
        if not items:
            previous, old_values = (), ()
            sources = users = None
            answers.append(())
            continue

        # A single widely read change may also justify a fresh evaluation.
        rebuild = 2 * len(dirty) > len(fields)
        if users is not None and dirty and not rebuild:
            rebuild = any(2 * len(users.get(f, ())) > len(sources) for f in dirty)
        if (previous and not rebuild and
                (same or _overlap(items, sources if sources else previous))):
            if dirty and users is None:
                # The previous computation did not record field reads.
                sources = _Lookup(missing)
                users = defaultdict(set)
            elif dirty:
                for name in dirty:
                    for key in users.pop(name, ()):
                        sources.pop(key, None)
            elif sources is None:
                sources = _Lookup(missing)
                sources.update(zip(previous, old_values))
            values = _expand(items, sources)
        else:
            sources = users = None
            keys = _basis(items)
            work = items if keys is None else keys
            if fields:
                raw = tuple(score(x, fields.__getitem__) for x in work)
            else:
                raw = tuple(map(score, work))
            # These are the real stage-one results. Never rescore a probe.
            values, posts = _second(post, raw, posts)
            if keys is not None:
                sources = _Lookup(missing)
                sources.update(zip(keys, values))
                values = values * len(items) if len(keys) == 1 else _expand(items, sources)

        if not k:
            answer = values
        elif values == old_values:
            answer = answers[-1]
        else:
            answer = _rank(values, k)
        answers.append(answer)
        previous, old_values = items, values
    return tuple(answers)
