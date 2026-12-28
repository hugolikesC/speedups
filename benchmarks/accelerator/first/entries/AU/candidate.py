"""Per-job result table with disposable field subscriptions."""

from collections import defaultdict
from operator import itemgetter


def _watch(score, item, fields, listeners):
    def read(name):
        listeners[name].add(item)
        return fields[name]

    return score(item, read)


class _Results(dict):
    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields
        self.listeners = defaultdict(set) if fields else None

    def __missing__(self, item):
        if self.fields:
            raw = _watch(self.score, item, self.fields, self.listeners)
        else:
            raw = self.score(item)
        value = self.post(raw)
        self[item] = value
        return value

    def edit(self, changes, save):
        removed = [] if save else None
        for name, value in changes:
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            # Leave other subscriptions alone until their own fields change.
            for item in self.listeners.pop(name, ()):
                old = self.pop(item, None)
                if save and old is not None:
                    removed.append((item, old))
        return removed


def _gather(items, table):
    if len(items) > 1:
        return itemgetter(*items)(table)
    if items:
        return (table[items[0]],)
    return ()


def _fresh(score, post, fields, items):
    # Avoid a table for small requests. Collapse high multiplicity within
    # a single frame even when later frames are unlikely to share work.
    if len(items) >= 32:
        unique = set(items)
        if len(unique) * 2 <= len(items):
            if fields:
                table = {x: post(score(x, fields.__getitem__)) for x in unique}
            else:
                table = {x: post(score(x)) for x in unique}
            return _gather(items, table)
    if fields:
        return tuple(post(score(x, fields.__getitem__)) for x in items)
    return tuple(map(post, map(score, items)))


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    return tuple(sorted(range(len(values)), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        values = _fresh(score, post, fields, items)
        return (_rank(values, k) if k else values,)

    # Skip subscriptions on short jobs or broad refreshes.
    table = None
    if len(frames) >= 4 and (not fields or
            min(len(frames[i][0]) for i in (1, 2, -1)) * 2 < len(fields)):
        table = _Results(score, post, fields)
    cold = 0
    previous = None
    previous_values = None
    members = None
    replies = []
    for changes, items in frames:
        same = items == previous
        if same and not changes:
            replies.append(replies[-1])
            continue

        if table is None:
            if changes:
                if same and all(fields[name] == v for name, v in changes):
                    replies.append(replies[-1])
                    continue
                fields.update(changes)
            values = _fresh(score, post, fields, items)
        else:
            if not same:
                members = None
            if changes:
                before = len(table)
                removed = table.edit(changes, same and k)
                if same and len(table) == before:
                    replies.append(replies[-1])
                    continue
                if removed and len(removed) * 4 <= len(items):
                    if members is None:
                        members = set(items)
                    # Only a changed value reaching the old cutoff from
                    # either side can affect the retained top positions.
                    for item, old in removed:
                        if item in members:
                            new = table[item]
                            if old != new and (old >= floor or new >= floor):
                                break
                    else:
                        replies.append(replies[-1])
                        previous_values = None
                        continue
            start = len(table)
            values = _gather(items, table)
            if previous is not None and items:
                cold = cold + 1 if (len(table) - start) * 2 > len(items) else 0
                if cold >= 2:
                    table = None

        if not k:
            reply = values
        elif values == previous_values:
            reply = replies[-1]
        else:
            reply = _rank(values, k)
        if k and table is not None:
            floor = values[reply[-1]]
        replies.append(reply)
        previous = items
        previous_values = values
    return tuple(replies)
