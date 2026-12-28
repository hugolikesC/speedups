"""Reuse a finished frame before paying for finer-grained reuse."""

from collections import defaultdict
from operator import itemgetter


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def _fresh(score, post, fields, items):
    # A short prefix can justify coalescing a repetitive first batch.
    keys = items
    if len(items) >= 16 and len(set(items[:16])) <= 8:
        keys = dict.fromkeys(items)
    if fields:
        results = (post(score(x, fields.__getitem__)) for x in keys)
    else:
        results = map(post, map(score, keys))
    if len(keys) < len(items):
        return itemgetter(*items)(dict(zip(keys, results)))
    return tuple(results)


class _Memo(dict):
    def __missing__(self, x):
        value = self.post(self.score(x))
        self[x] = value
        return value


def _plain(score, post, k, frames):
    last = memo = None
    out = []
    for _, items in frames:
        if items != last:
            if memo is not None and items and items[0] not in memo and items[-1] not in memo:
                memo = None
            if memo is None and last and items and items[0] in last:
                memo = _Memo(zip(last, values))
                memo.score, memo.post = score, post
            if memo is None:
                values = _fresh(score, post, None, items)
            else:
                values = tuple(map(memo.__getitem__, items))
            reply = _reply(values, k)
            last = items
        out.append(reply)
    return tuple(out)


class _Layout:
    """Index only a repeated order that has seen an effective write."""

    def __init__(self, score, post, fields, items):
        self.score, self.post, self.fields = score, post, fields
        self.users = defaultdict(set)
        self.cache = dict.fromkeys(items)
        self.gather = itemgetter(*items)
        for x in self.cache:
            self.cache[x] = self.post(self.raw(x))

    def raw(self, x):
        def read(name):
            self.users[name].add(x)
            return self.fields[name]
        return self.score(x, read)

    def repair(self, touched, cutoff):
        dirty = set()
        for name in touched:
            dirty.update(self.users.pop(name, ()))
        if len(dirty) == len(self.cache):
            return None  # Retire the index for this layout.
        visible = False
        for x in dirty:
            old = self.cache[x]
            new = self.post(self.raw(x))
            if old != new:
                self.cache[x] = new
                if cutoff is None or old >= cutoff or new >= cutoff:
                    visible = True
        return visible


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        changes, items = frames[0]
        fields = dict(initial) if initial else None
        if changes:
            fields.update(changes)
        return (_reply(_fresh(score, post, fields, items), k),)
    if not initial:
        return _plain(score, post, k, frames)

    fields = dict(initial)
    last = cutoff = plan = None
    writes = ()
    out = []
    for i, (changes, items) in enumerate(frames):
        if items != last:
            plan = None
            if changes:
                fields.update(changes)
                writes = changes
            values = _fresh(score, post, fields, items)
        else:
            # Consecutive identical assignments are idempotent, even across
            # any number of frames that assigned nothing.
            if not changes or changes == writes:
                out.append(reply)
                continue
            writes = changes
            touched = []
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    touched.append(name)
            if not touched:
                out.append(reply)
                continue
            if plan is None and len(items) > 1 and _more_edits(frames, i, items, writes):
                plan = _Layout(score, post, fields, items)
            elif plan:
                visible = plan.repair(touched, cutoff)
                if visible is False:
                    out.append(reply)
                    continue
                if visible is None:
                    plan = False
            if plan:
                values = plan.gather(plan.cache)
            else:
                values = _fresh(score, post, fields, items)
        reply = _reply(values, k)
        if k:
            cutoff = values[reply[-1]]
        last = items
        out.append(reply)
    return tuple(out)


def _more_edits(frames, i, items, writes):
    # The outer loop skips index construction throughout this same quiet run.
    for j in range(i + 1, len(frames)):
        changes, following = frames[j]
        if following != items:
            return False
        if changes and changes != writes:
            return True
    return False
