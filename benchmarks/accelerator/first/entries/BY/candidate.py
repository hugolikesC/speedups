"""One-job reuse for pure two-stage calculations."""

from collections import defaultdict
from heapq import nlargest
from operator import itemgetter


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    indices = range(len(values))
    if 12 * k < len(values):
        return tuple(nlargest(k, indices, key=values.__getitem__))
    return tuple(sorted(indices, key=values.__getitem__, reverse=True)[:k])


def _once(score, post, k, state, items):
    # Avoid building an index for a single mostly distinct batch.
    sample = items[:32]
    group = len(sample) > 1 and 4 * len(set(sample)) <= 3 * len(sample)
    if group:
        keys = dict.fromkeys(items)
        if state is None:
            for x in keys:
                keys[x] = post(score(x))
        else:
            for x in keys:
                keys[x] = post(score(x, state.__getitem__))
        values = itemgetter(*items)(keys)
    elif state is None:
        values = tuple(map(post, map(score, items)))
    else:
        values = tuple(post(score(x, state.__getitem__)) for x in items)
    return _rank(values, k) if k else values


class _Fields(dict):
    """Keep fixed fields resident and load changing fields once per score."""

    __slots__ = ('live', 'users', 'seen', 'item')

    def __missing__(self, name):
        self.users[name].add(self.item)
        self.seen.append(name)
        self[name] = value = self.live[name]
        return value


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    first, batch = frames[0]
    fields = None
    last = {}
    if initial:
        fields = _Fields(initial)
        fields.update(first)
        # Ignore names that never differ from the first frame.
        for t in range(1, len(frames)):
            for name, value in frames[t][0]:
                if name in last or value != fields[name]:
                    last[name] = t
    if not last and (len(frames) == 1 or all(xs == batch for _, xs in frames)):
        return (_once(score, post, k, fields, batch),) * len(frames)

    if initial:
        fields.live = live = {name: fields.pop(name) for name in last}
        fields.users = users = defaultdict(set)
        fields.seen = seen = []

    posts = {}

    def evaluate(x):
        if initial:
            fields.item = x
            raw = score(x, fields.__getitem__)
            if seen:
                for name in seen:
                    del fields[name]
                seen.clear()
        else:
            raw = score(x)
        value = posts.get(raw)
        if value is None:
            posts[raw] = value = post(raw)
        return value

    output = []
    cache = {}
    previous = None
    for t, (changes, items) in enumerate(frames):
        dirty = None
        if t and changes:
            for name, value in changes:
                before = live.get(name)
                if before is None:
                    continue
                changed = before != value
                if last[name] == t:
                    # Retire the dependency even if the last edit was a no-op.
                    fields[name] = value
                    del live[name]
                elif changed:
                    live[name] = value
                else:
                    continue
                bucket = users.pop(name, None)
                if changed and bucket:
                    if dirty is None:
                        dirty = bucket
                    else:
                        dirty.update(bucket)

        if items == previous:
            if not dirty:
                output.append(reply)
                continue
            rebuild = False
            for x in dirty:
                old = cache.pop(x, None)
                if x in active:
                    cache[x] = new = evaluate(x)
                    if old != new and (not k or old >= cutoff or new >= cutoff):
                        rebuild = True
            if not rebuild:
                output.append(reply)
                continue
        else:
            if dirty:
                for x in dirty:
                    cache.pop(x, None)
            active = set(items)
            for x in active:
                if x not in cache:
                    cache[x] = evaluate(x)
            gather = itemgetter(*items) if len(items) > 1 else None
            previous = items

        values = gather(cache) if gather else tuple(map(cache.__getitem__, items))
        if k:
            reply = _rank(values, k)
            cutoff = values[reply[-1]]
        else:
            reply = values
        output.append(reply)
    return tuple(output)
