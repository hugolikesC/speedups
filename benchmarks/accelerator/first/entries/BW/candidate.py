"""Reuse complete stages first, then individual values and ordered runs."""

from collections import defaultdict
from itertools import groupby


class _Table(dict):
    def __init__(self, fn):
        self.fn = fn

    def __missing__(self, key):
        value = self[key] = self.fn(key)
        return value


class _Watch:
    """Track reads only during a stretch with the same item layout."""

    def __init__(self, score, fields, items):
        self.score, self.fields = score, fields
        self.users = defaultdict(set)
        self.values = {x: self.evaluate(x) for x in dict.fromkeys(items)}

    def evaluate(self, x):
        def read(name):
            self.users[name].add(x)
            return self.fields[name]
        return self.score(x, read)

    def refresh(self, edits):
        dirty = set()
        for name in edits:
            dirty.update(self.users.pop(name, ()))
        changed = False
        for x in dirty:
            value = self.evaluate(x)
            if value != self.values[x]:
                self.values[x] = value
                changed = True
        return changed


def _project(table, keys, old_keys, old_values):
    n = len(keys)
    if not n:
        return ()
    first = keys[0]
    if first == keys[-1] and keys.count(first) == n:
        return (table[first],) * n

    # Build no per-key entries for an apparently diverse cold batch.
    if n >= 16:
        mid = n // 2
        if table and keys[mid] in table and (first in table or keys[-1] in table):
            return tuple(map(table.__getitem__, keys))
        if old_values and len(old_keys) == n:
            hits = ((first == old_keys[0]) + (keys[mid] == old_keys[mid])
                    + (keys[-1] == old_keys[-1]))
            if hits >= 2:
                # The previous direct evaluation paid for these answers.
                table.update(zip(old_keys, old_values))
                return tuple(map(table.__getitem__, keys))
        if len(set(keys[:16])) <= 14:
            return tuple(map(table.__getitem__, keys))
    return tuple(map(table.fn, keys))


def _rank_runs(raw, table, k):
    # Stable sorting of intervals preserves position order across equal bands.
    intervals = []
    start = 0
    for value, run in groupby(raw):
        stop = start + len(list(run))
        intervals.append((table[value], start, stop))
        start = stop
    intervals.sort(key=lambda interval: interval[0], reverse=True)
    positions = []
    for _, start, stop in intervals:
        positions.extend(range(start, min(stop, start + k - len(positions))))
        if len(positions) == k:
            break
    return tuple(positions)


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1 and not k and len(frames[0][1]) < 16:
        changes, items = frames[0]
        if initial:
            fields.update(changes)
            raw = (score(x, fields.__getitem__) for x in items)
        else:
            raw = map(score, items)
        return (tuple(map(post, raw)),)

    source = _Table((lambda x: score(x, fields.__getitem__)) if initial else score)
    finish = _Table(post)
    old_items = old_raw = old_values = answer = ()
    replies = []
    watch = None
    for i, (changes, items) in enumerate(frames):
        edits = changes and [name for name, v in changes if fields[name] != v]
        if edits:
            fields.update(changes)
            source.clear()
        n = len(items)
        if items != old_items:
            watch = None
        elif not edits:
            replies.append(answer)
            continue
        elif watch:
            if not watch.refresh(edits):
                replies.append(answer)
                continue
        elif n >= 16 and len(frames) - i >= 6 and 4 * len(edits) <= len(fields):
            watch = _Watch(score, fields, items)
        if watch:
            raw = tuple(map(watch.values.__getitem__, items))
        else:
            if len(source) > 2 * n:
                source.clear()
            raw = _project(source, items, old_items, () if edits else old_raw)
        old_items = items
        if raw != old_raw:
            if len(finish) > 2 * n:
                finish.clear()
            if k and raw[0] == raw[-1] and raw.count(raw[0]) == n:
                # A common unknown post result still ties every position.
                answer = tuple(range(k))
                old_values = None
            elif (k and n >= 32 and raw[:6].count(raw[0]) == 6
                  and raw[-6:].count(raw[-1]) == 6):
                answer = _rank_runs(raw, finish, k)
                old_values = None
            else:
                values = _project(finish, raw, old_raw, old_values)
                if not k:
                    answer = values
                elif values != old_values:
                    answer = _rank(values, k)
                old_values = values
            old_raw = raw
        replies.append(answer)
    return tuple(replies)
