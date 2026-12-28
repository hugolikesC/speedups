"""First-job scoring with selective snapshots of reused regions."""

from itertools import repeat


_BLOCK = 128


class _Reads(dict):
    """A value snapshot populated once per distinct field of one block."""

    __slots__ = ("fields",)

    def __missing__(self, name):
        value = self[name] = self.fields[name]
        return value

    def stale(self, changes):
        if len(changes) < len(self):
            for name, value in changes:
                if self.get(name, value) != value:
                    return True
        else:
            for name, value in self.items():
                if self.fields[name] != value:
                    return True
        return False


class _Posts(dict):
    """Only a raw integer matters to this stage, even across field edits."""

    __slots__ = ("post",)

    def __missing__(self, raw):
        if len(self) >= 256:
            self.clear()
        value = self[raw] = self.post(raw)
        return value


def _evaluate(items, score, posts, fields):
    # Compact duplicate-heavy batches. Bound the size of the integer key table.
    compact = 24 <= len(items) <= 2048 and len(set(items[:16])) <= 6
    keys = dict.fromkeys(items) if compact else items
    if fields is None:
        raw = map(score, keys)
    else:
        # Lazily bind a fresh fields.__getitem__ for each call, never retain it.
        readers = map(dict.__getitem__.__get__, repeat(fields))
        raw = map(score, keys, readers)

    finish = posts.post
    if len(keys) >= 32:
        raw = tuple(raw)
        variety = len(set(raw[:16]))
        if variety == 1 and raw.count(raw[0]) == len(raw):
            return (posts[raw[0]],) * len(items)
        if variety <= 6:
            finish = posts.__getitem__
    if compact:
        if len(keys) == 1:
            return (posts[next(raw)],) * len(items)
        by_item = dict(zip(keys, map(finish, raw)))
        return tuple(map(by_item.__getitem__, items))
    return tuple(map(finish, raw))


def _shared(items, following):
    # A cheap rejection at the start of each block precedes full equality.
    keep = set()
    for start in range(0, min(len(items), len(following)), _BLOCK):
        if items[start] == following[start]:
            end = start + _BLOCK
            if items[start:end] == following[start:end]:
                keep.add(start)
    return keep


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if not k and len(frames) == 1 and len(frames[0][1]) < 24:
        changes, items = frames[0]
        if fields is None:
            return (tuple(map(post, map(score, items))),)
        fields.update(changes)
        return (tuple(post(score(x, fields.__getitem__)) for x in items),)

    posts = _Posts()
    posts.post = post
    replies = []
    saved = {}
    for i, (changes, items) in enumerate(frames):
        if changes:
            fields.update(changes)
        keep = _shared(items, frames[i + 1][1]) if i + 1 < len(frames) else ()
        if not saved and not keep:
            # New inputs need neither a field trace nor a block dispatch loop.
            values = _evaluate(items, score, posts, fields)
        else:
            pending = {}
            values = []
            same = bool(saved) and len(items) == len(frames[i - 1][1])
            for start in range(0, len(items), _BLOCK):
                entry = saved.get(start)
                if entry is None or (changes and entry[1].stale(changes)):
                    source = fields
                    if start in keep and fields is not None:
                        source = _Reads()
                        source.fields = fields
                    block = _evaluate(items[start:start + _BLOCK], score, posts, source)
                    if entry is None or block != entry[0]:
                        same = False
                    entry = (block, source)
                if start in keep:
                    pending[start] = entry
                values.extend(entry[0])
            saved = pending
            if same:
                replies.append(replies[-1])
                continue

        if not k:
            reply = tuple(values)
        elif k == 1:
            reply = (values.index(max(values)),)
        else:
            order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
            reply = tuple(order[:k])
        replies.append(reply)
    return tuple(replies)
