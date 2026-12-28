"""Reuse a completed pass within one job and expire sparse reads on demand."""

from heapq import nlargest


def _reply(levels, k):
    if not k:
        return levels
    if k == 1:
        return (levels.index(max(levels)),)
    positions = range(len(levels))
    if 12 * k < len(levels):
        return tuple(nlargest(k, positions, key=levels.__getitem__))
    return tuple(sorted(positions, key=levels.__getitem__, reverse=True)[:k])


class _Index(dict):
    """A projection table for one fixed field state."""

    def __init__(self, score, post, fields):
        self.score = score
        self.post = post
        self.fields = fields

    def __missing__(self, item):
        raw = self.score(item, self.fields.__getitem__) if self.fields else self.score(item)
        self[item] = value = self.post(raw)
        return value


def run(score, post, k, payload):
    """Return one ordered result or one tuple of winning positions per frame."""
    initial, frames = payload
    count = len(frames)
    if not count:
        return ()
    if initial and count >= 4:
        # Few chances to reuse work or broad edits favor the simple pass.
        sizes = [len(changes) for changes, _ in frames[1:] if changes]
        if len(sizes) >= 3 and 2 * sum(sizes) <= len(sizes) * len(initial):
            return _sparse(score, post, k, initial, frames)

    fields = dict(initial)
    previous = table = None
    replies = []
    for changes, items in frames:
        if changes and any(fields[name] != value for name, value in changes):
            fields.update(changes)
            previous = table = None
        if items == previous:
            replies.append(reply)
            continue

        # An order change can justify indexing the pass we already paid for.
        if items and previous and table is None:
            if items[0] in previous or items[-1] in previous:
                table = _Index(score, post, fields)
                table.update(zip(previous, levels))
        if table is not None and items and (items[0] in table or items[-1] in table):
            current = tuple(map(table.__getitem__, items))
        else:
            table = None
            if len(items) >= 16 and 2 * len(set(items[:32])) <= min(32, len(items)):
                table = _Index(score, post, fields)
                current = tuple(map(table.__getitem__, items))
            elif fields:
                current = tuple(post(score(x, fields.__getitem__)) for x in items)
            else:
                current = tuple(map(post, map(score, items)))
        if not k or previous is None or current != levels:
            reply = _reply(current, k)
        previous, levels = items, current
        replies.append(reply)
    return tuple(replies)


def _sparse(score, post, k, initial, frames):
    # Give each field version an exclusive end frame. Ignore no-op writes.
    end = len(frames)
    fields = {name: [value, end] for name, value in initial}
    latest = fields.copy()
    batches = []
    for t, (changes, _) in enumerate(frames):
        batch = []
        for name, value in changes:
            old = latest[name]
            if value != old[0]:
                old[1] = t
                latest[name] = version = [value, end]
                batch.append((name, version))
        batches.append(batch)
    del latest

    due = [[] for _ in frames]

    def compute(item):
        until = end

        def read(name):
            nonlocal until
            value, stop = fields[name]
            if stop < until:
                until = stop
            return value

        raw = score(item, read)
        del read
        if until < end:
            due[until].append(item)
        return post(raw)

    cache = {}
    replies = []
    previous = levels = None
    for t, (_, items) in enumerate(frames):
        if batches[t]:
            fields.update(batches[t])
        expired, due[t] = due[t], None
        if items == previous:
            rebuild = False
            for item in expired:
                if item not in active:
                    del cache[item]
                    continue
                old = cache[item]
                cache[item] = new = compute(item)
                if new != old and not rebuild:
                    if not k or old > cutoff or new > cutoff:
                        rebuild = True
                    elif old == cutoff or new == cutoff:
                        # A tie behind the final winner cannot affect the order.
                        if prefix is None:
                            prefix = set(items[:reply[-1] + 1])
                        rebuild = item in prefix
            if not rebuild:
                replies.append(reply)
                continue
        else:
            for item in expired:
                del cache[item]
            active = dict.fromkeys(items)
            for item in active:
                if item not in cache:
                    cache[item] = compute(item)
            previous = items

        current = tuple(map(cache.__getitem__, items))
        prefix = None
        # Old levels can lag losing edits, but still produce the saved reply.
        if not k or current != levels:
            reply = _reply(current, k)
            if k:
                cutoff = current[reply[-1]]
            levels = current
        replies.append(reply)
    return tuple(replies)
