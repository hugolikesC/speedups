"""Share final values across one job, indexing only fields that can change."""

from itertools import chain
from operator import itemgetter


def _top(values, k):
    if k == 1:
        return (values.index(max(values)),)
    positions = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(positions[:k])


class _Watched(dict):
    """Source to final result, filled on demand as each frame is gathered."""

    __slots__ = ("score", "post", "fields", "users", "key")

    def __init__(self, score, post, fields, moving):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = moving

    def read(self, name):
        users = self.users.get(name)
        # Keep a lone subscriber inline until a second key reads the field.
        if users is None:
            if name in self.users:
                self.users[name] = self.key
        elif type(users) is int:
            if users != self.key:
                self.users[name] = {users, self.key}
        else:
            users.add(self.key)
        return self.fields[name]

    def __missing__(self, key):
        self.key = key
        result = self.post(self.score(key, self.read))
        self[key] = result
        return result

    def replace(self, edits):
        invalidated = False
        for name, value in edits:
            if self.fields[name] == value:
                continue
            self.fields[name] = value
            users = self.users[name]
            if users is not None:
                invalidated = True
                # An old branch can still subscribe a key. Evicting it is safe.
                if type(users) is int:
                    self.pop(users, None)
                else:
                    for key in users:
                        self.pop(key, None)
                self.users[name] = None
        return invalidated


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = None
    if initial:
        fields = dict(initial)
        fields.update(frames[0][0])

    # Reapplying the same absolute replacements cannot change the state.
    copies = 1
    if len(frames) > 1 and frames[0] == frames[-1] and frames.count(frames[0]) == len(frames):
        copies = len(frames)
        frames = frames[:1]

    if len(frames) == 1:
        items = frames[0][1]
        n = len(items)
        if not n:
            return ((),) * copies
        x = items[0]
        if items[-1] == x and items.count(x) == n:
            if k:
                return (tuple(range(k)),) * copies
            raw = score(x) if fields is None else score(x, fields.__getitem__)
            return ((post(raw),) * n,) * copies
        if n < 16:
            if fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
            return (_top(values, k) if k else values,) * copies
        table = dict.fromkeys(items)
    else:
        batches = tuple(map(itemgetter(1), frames))
        n = sum(map(len, batches))
        table = dict.fromkeys(chain.from_iterable(batches))
        if k and len(table) == 1:
            return (tuple(range(k)),) * len(frames)

    moving = None
    if len(table) * 4 > n * 3:
        # Little source reuse. Avoid filling the table or tracking reads.
        table = None
    else:
        if fields is not None:
            moving = dict.fromkeys(name for edits, _ in frames for name, value in edits
                                   if fields[name] != value)
        if moving:
            table = _Watched(score, post, fields, moving)
        else:
            # Assign existing values only. Neither iterator changes key order.
            if fields is None:
                raw = map(score, table)
            else:
                raw = (score(x, fields.__getitem__) for x in table)
            table.update(zip(table, map(post, raw)))

    replies = []
    previous = ranked = None
    for edits, items in frames:
        if edits and replies:
            if moving:
                if table.replace(edits):
                    previous = None
            elif table is None:
                fields.update(edits)
                previous = None
        if items == previous:
            replies.append(replies[-1])
            continue
        if table is None:
            if fields is None:
                values = tuple(map(post, map(score, items)))
            else:
                values = tuple(post(score(x, fields.__getitem__)) for x in items)
        elif len(items) > 1:
            values = itemgetter(*items)(table)
        elif items:
            values = (table[items[0]],)
        else:
            values = ()
        previous = items
        if k:
            if values != ranked:
                leaders = _top(values, k)
                ranked = values
            replies.append(leaders)
        else:
            replies.append(values)
    return tuple(replies) * copies
