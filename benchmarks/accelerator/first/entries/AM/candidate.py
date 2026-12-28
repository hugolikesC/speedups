"""Reuse completed batches before building an index of individual answers."""

from collections import defaultdict


def _cold(score, post, fields, items):
    # Keep the first occurrence of each input. Unique batches need no expansion.
    keys = dict.fromkeys(items) if len(items) > 1 else items
    if fields:
        values = tuple(post(score(x, fields.__getitem__)) for x in keys)
    else:
        values = tuple(map(post, map(score, keys)))
    if len(keys) == len(items):
        return values
    if len(keys) == 1:
        return values * len(items)
    lookup = dict(zip(keys, values))
    return tuple(map(lookup.__getitem__, items))


def _select(values, k):
    if not k:
        return values
    if k == 1:
        return (values.index(max(values)),)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


class _Memo(dict):
    def __init__(self, score, post, fields, track):
        self.score = score
        self.post = post
        self.fields = fields
        self.users = defaultdict(set) if track else None

    def __missing__(self, item):
        if self.users is not None:
            def read(name):
                self.users[name].add(item)
                return self.fields[name]
            raw = self.score(item, read)
        elif self.fields:
            raw = self.score(item, self.fields.__getitem__)
        else:
            raw = self.score(item)
        value = self[item] = self.post(raw)
        return value


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    changes, items = frames[0]
    fields.update(changes)
    values = _cold(score, post, fields, items)
    reply = _select(values, k)
    if len(frames) == 1:
        return (reply,)

    out = [reply]
    last = hot = (items, values, reply)
    memo = None
    linked = False
    # Old values for exactly the fields that differ from the protected batch.
    undo = {}
    for step in range(1, len(frames)):
        changes, items = frames[step]
        changed = 0
        before = len(memo) if memo is not None else 0
        for name, value in changes:
            old = fields[name]
            if old == value:
                continue
            fields[name] = value
            changed += 1
            if undo.setdefault(name, old) == value:
                del undo[name]
            if memo is not None and memo.users is not None:
                for item in memo.users.pop(name, ()):
                    memo.pop(item, None)

        if changed and memo is not None and memo.users is None:
            memo = None
        intact = not changed or (linked and memo is not None and len(memo) == before)
        if intact and items == last[0]:
            # A run of equal batches earns protection across one-off interruptions.
            hot = last
            undo.clear()
        elif not undo and items == hot[0]:
            last = hot
            linked = False
        else:
            if memo is None:
                # A shared endpoint suggests that indexing previous work may pay.
                if items and (items[0] in last[0] or items[-1] in last[0]):
                    if not changed:
                        memo = _Memo(score, post, fields, False)
                        memo.update(zip(last[0], last[1]))
                    elif changed < len(fields) and step + 1 < len(frames):
                        # Earlier values have no read history. Start tracking now.
                        memo = _Memo(score, post, fields, True)
            elif before and not memo:
                # All keys were invalidated. Skip rebuilding links for this frame.
                memo = None

            linked = memo is not None
            if linked:
                values = tuple(map(memo.__getitem__, items))
            else:
                values = _cold(score, post, fields, items)
            if k and values == last[1]:
                reply = last[2]
            else:
                reply = _select(values, k)
            last = (items, values, reply)
        out.append(last[2])
    return tuple(out)
