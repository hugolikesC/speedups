"""Share final values and repair only potentially visible edits."""

from collections import defaultdict
from operator import itemgetter


class _Fields:
    __slots__ = ("data", "users", "key")

    def __init__(self, initial):
        self.data = dict(initial)
        self.users = defaultdict(set)

    def read(self, name):
        return self.data[name]

    def record(self, name):
        self.users[name].add(self.key)
        return self.data[name]

    def replace(self, changes, scores):
        old = {}
        for name, value in changes:
            if self.data[name] != value:
                self.data[name] = value
                # Consume this field's subscriptions. Old branches on other
                # fields can cause extra invalidations, never missed edits.
                for key in self.users.pop(name, ()):
                    prior = scores.pop(key, None)
                    if prior is not None:
                        old[key] = prior
        return old


def _reply(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    if k * 4 <= len(values):
        best = max(values)
        if values.count(best) >= k:
            # Disjoint forward searches find a complete winning tie in order.
            winners = []
            start = 0
            for _ in range(k):
                pos = values.index(best, start)
                winners.append(pos)
                start = pos + 1
            return tuple(winners)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def _once(score, post, k, initial, changes, items):
    # Neither input stage needs a cross-frame index.
    if not items:
        return ()
    keys = dict.fromkeys(items)
    if k and len(keys) == 1:
        return tuple(range(k))
    if initial:
        fields = _Fields(initial)
        fields.data.update(changes)
        raw = tuple(score(x, fields.read) for x in keys)
    else:
        raw = tuple(map(score, keys))
    outputs = dict.fromkeys(raw)
    if len(outputs) == 1:
        return tuple(range(k)) if k else (post(raw[0]),) * len(items)
    if len(outputs) == len(raw):
        values = tuple(map(post, raw))
    else:
        for value in outputs:
            outputs[value] = post(value)
        values = itemgetter(*raw)(outputs)
    if len(keys) != len(items):
        values = itemgetter(*items)(dict(zip(keys, values)))
    return _reply(values, k)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if len(frames) == 1:
        return (_once(score, post, k, initial, *frames[0]),)

    fields = _Fields(initial) if initial else None
    last_edit = len(frames) - 1 if initial else 0
    while last_edit and not frames[last_edit][0]:
        last_edit -= 1
    scores, outputs = {}, {}
    replies = []
    previous = None
    for number, (changes, items) in enumerate(frames):
        old = fields.replace(changes, scores) if changes else None
        rebuild = items != previous
        values = None
        if rebuild:
            previous = items
            select = itemgetter(*items) if len(items) > 1 else None
            # A permutation of known keys needs only a bulk gather.
            if scores and select and not old:
                try:
                    values = select(scores)
                except KeyError:
                    pass
            active = set(items) if values is None else None
            pending = active or ()
        elif old:
            if active is None:
                active = set(items)
            pending = active.intersection(old)
        else:
            replies.append(replies[-1])
            continue

        for key in pending:
            if key in scores:
                continue
            if fields is None:
                raw = score(key)
            elif number < last_edit:
                fields.key = key
                raw = score(key, fields.record)
            else:
                raw = score(key, fields.read)
            value = outputs.get(raw)
            if value is None:
                value = outputs[raw] = post(raw)
            scores[key] = value
            if rebuild or value == old[key]:
                continue
            # An outsider tied with the last winner matters only at or
            # before that position. Build that prefix set only on demand.
            if not k or value > cutoff or old[key] > cutoff:
                rebuild = True
            elif value == cutoff or old[key] == cutoff:
                if prefix is None:
                    prefix = set(items[:answer[-1] + 1])
                if key in prefix:
                    rebuild = True

        if rebuild:
            if values is None:
                values = select(scores) if select else tuple(map(scores.__getitem__, items))
            answer = _reply(values, k)
            if k:
                cutoff = values[answer[-1]]
                prefix = None
        replies.append(answer)
    return tuple(replies)
