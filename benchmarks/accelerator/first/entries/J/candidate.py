"""A short observation chooses where to share work in one job."""

from itertools import chain, islice

_LIMIT = 4096


class _Memo(dict):
    def __init__(self, fn, fields=None, after=None):
        self.fn = fn
        self.fields = fields
        self.after = after
        self.track = False
        self.users = {}
        self.left = _LIMIT

    def read(self, name):
        self.users.setdefault(name, {})[self.item] = None
        return self.fields[name]

    def __missing__(self, x):
        if not self.left:
            self.clear()
            self.users.clear()
            self.left = _LIMIT
        self.left -= 1
        if self.fields is None:
            value = self.fn(x)
        elif self.track:
            self.item = x
            value = self.fn(x, self.read)
        else:
            value = self.fn(x, self.fields.__getitem__)
        if self.after is not None:
            value = self.after(value)
        self[x] = value
        return value


def _reuse(head, n, memo):
    distinct = set(head)
    if len(distinct) < len(head) and (n >= 64 or 4 * len(distinct) <= 3 * len(head)):
        return True
    return memo is not None and 2 * len(memo.keys() & distinct) >= len(distinct)


def _share(items, memo, frames, i):
    n = len(items)
    if n < 8:
        return memo is not None and items[0] in memo
    head = items[:16]
    if _reuse(head, n, memo) or (n >= 32 and items[n // 2] in head):
        return True
    if n > _LIMIT or i + 1 == len(frames):
        return False
    # Two real upcoming keys can flag a shuffled working set. No callbacks.
    edits, upcoming = frames[i + 1]
    return (2 * len(upcoming) >= n and (edits or upcoming != items)
            and upcoming[0] != upcoming[1]
            and upcoming[0] in items and upcoming[1] in items)


def _leaders(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if 32 * k <= len(values):
        # Tied maxima can settle the whole ranking with three linear scans.
        peak = max(values)
        if values.count(peak) >= k:
            result = []
            start = 0
            for _ in range(k):
                pos = values.index(peak, start)
                result.append(pos)
                start = pos + 1
            return tuple(result)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    covered = False
    source = finish = previous = ranked = None
    replies = []
    for i, (changes, items) in enumerate(frames):
        dirty = False
        for name, new in changes:
            if fields[name] != new:
                fields[name] = new
                users = source.users.pop(name, ()) if source is not None else ()
                if not covered or users:
                    dirty = True
                for x in users:
                    source.pop(x, None)

        if not dirty and items == previous:
            replies.append(replies[-1])
            continue
        previous = items
        covered = False
        n = len(items)
        if not n:
            replies.append(())
            continue
        x = items[0]
        if n == 1 or (items[-1] == x == items[n // 2] and items.count(x) == n):
            if k:
                replies.append(tuple(range(k)))
            else:
                if source is not None:
                    value = source[x]
                else:
                    raw = score(x) if fields is None else score(x, fields.__getitem__)
                    value = post(raw) if finish is None else finish[raw]
                replies.append((value,) * n)
            continue

        if _share(items, source, frames, i):
            if source is None:
                source = _Memo(score, fields, post)
            source.track = i + 1 < len(frames)
            if finish is not None:
                source.after = finish.__getitem__
            # With this many free writes the dependency index cannot reset
            # during the frame. An unobserved field edit then permits replay.
            covered = n <= source.left
            values = tuple(map(source.__getitem__, items))
        else:
            if fields is None:
                raw = map(score, items)
            else:
                raw = (score(x, fields.__getitem__) for x in items)
            transform = post
            if n >= 32:
                # Consume actual scores once. Distinct inputs can collapse here.
                head = tuple(islice(raw, 16))
                if _reuse(head, n, finish):
                    if finish is None:
                        finish = _Memo(post)
                    transform = finish.__getitem__
                raw = chain(head, raw)
            values = tuple(map(transform, raw))

        if not k:
            replies.append(values)
        elif values == ranked:
            replies.append(leaders)
        else:
            leaders = _leaders(values, k)
            ranked = values if n <= _LIMIT else None
            replies.append(leaders)
    return tuple(replies)
