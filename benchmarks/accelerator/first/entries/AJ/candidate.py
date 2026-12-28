"""Reuse short runs of scores under the field values they actually observed."""

from heapq import nlargest

_WIDTH = 32


def _reply(values, k):
    if not k:
        return tuple(values)
    positions = range(len(values))
    get = values.__getitem__
    if k == 1:
        return (max(positions, key=get),)
    if 12 * k < len(values):
        return tuple(nlargest(k, positions, key=get))
    return tuple(sorted(positions, key=get, reverse=True)[:k])


def _duplicates(items):
    prefix = items[:_WIDTH]
    return 4 * len(set(prefix)) < 3 * len(prefix)


def _evaluate(score, post, fields, items):
    if fields is None:
        return tuple(map(post, map(score, items)))
    return [post(score(x, fields.__getitem__)) for x in items]


def _once(score, post, fields, items, k):
    if _duplicates(items):
        keys = dict.fromkeys(items)
        results = dict(zip(keys, _evaluate(score, post, fields, keys)))
        return _reply(tuple(map(results.__getitem__, items)), k)
    return _reply(_evaluate(score, post, fields, items), k)


class _Reads(dict):
    """A block snapshot. Only a first read of a field enters Python here."""
    __slots__ = ('fields',)

    def __missing__(self, name):
        self[name] = value = self.fields[name]
        return value


class _Batch:
    def __init__(self, score, post, fields, items, k):
        self.items = items
        self.compact = _duplicates(items)
        self.keys = tuple(dict.fromkeys(items)) if self.compact else items
        self.blocks = []
        self.values = []
        for start in range(0, len(self.keys), _WIDTH):
            reads = _Reads()
            reads.fields = fields
            self.blocks.append(reads)
            part = self.keys[start:start + _WIDTH]
            self.values.extend(_evaluate(score, post, reads, part))
        self.finish(k)

    def finish(self, k):
        values = self.values
        if self.compact:
            lookup = dict(zip(self.keys, values))
            values = tuple(map(lookup.__getitem__, self.items))
        self.answer = _reply(values, k)

    def refresh(self, score, post, fields, k, touched):
        redo = False
        single = next(iter(touched)) if touched and len(touched) == 1 else None
        if k and not self.compact:
            last = self.answer[-1]
            cutoff = self.values[last]
        for index, reads in enumerate(self.blocks):
            if touched is None:
                # Other batches intervened. Values can even have changed back.
                if reads.items() <= fields.items():
                    continue
            elif (single not in reads if single else reads.keys().isdisjoint(touched)):
                continue
            start = index * _WIDTH
            block = slice(start, start + _WIDTH)
            reads.clear()
            new = _evaluate(score, post, reads, self.keys[block])
            old = self.values[block]
            if old == new:
                continue
            self.values[block] = new
            if not redo:
                if not k or self.compact:
                    redo = True
                else:
                    # All old and new positions in this block may be losers.
                    best = max(max(old), max(new))
                    redo = best > cutoff or (best == cutoff and start <= last)
        if redo:
            self.finish(k)


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1:
        changes, items = frames[0]
        if changes:
            fields.update(changes)
        return (_once(score, post, fields, items, k),)
    static = fields is None or not any(changes for changes, _ in frames)
    replies, recent = [], []
    previous = memo = None
    for i, (changes, items) in enumerate(frames):
        adjacent = items == previous
        previous = items
        if adjacent and not changes:
            replies.append(replies[-1])
            continue

        if static:
            # Retain individual results when nearby requests share a prefix set.
            if memo is None and i + 1 < len(frames):
                future = frames[i + 1][1]
                if items != future and len(set(items[:16]).intersection(future[:16])) >= 4:
                    memo = {}
            if memo is not None:
                for x in items:
                    if x not in memo:
                        raw = score(x) if fields is None else score(x, fields.__getitem__)
                        memo[x] = post(raw)
                replies.append(_reply(tuple(map(memo.__getitem__, items)), k))
            else:
                replies.append(_once(score, post, fields, items, k))
            continue

        touched = None
        if adjacent:
            touched = {name for name, value in changes if fields[name] != value}
            if not touched:
                replies.append(replies[-1])
                continue
        fields.update(changes)
        for batch in recent:
            if items == batch.items:
                batch.refresh(score, post, fields, k, touched)
                replies.append(batch.answer)
                break
        else:
            # A one-off request neither builds snapshots nor evicts a saved batch.
            if any(items == job[1] for job in frames[i + 1:i + 3]):
                batch = _Batch(score, post, fields, items, k)
                recent.insert(0, batch)
                del recent[2:]
                replies.append(batch.answer)
            else:
                replies.append(_once(score, post, fields, items, k))
    return tuple(replies)
