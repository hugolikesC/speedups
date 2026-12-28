"""Two-stage mapping with optional per-job lookup and stable tie handling."""

from heapq import nlargest
from itertools import chain, filterfalse, islice

_BLOCK = 4096


class _Post(dict):
    __slots__ = ("post",)

    def __missing__(self, raw):
        if len(self) >= _BLOCK:
            self.clear()
        value = self[raw] = self.post(raw)
        return value


def _repeats(head, n):
    # A small number of collisions matters more on a long remaining stream.
    m = len(head)
    lost = m - len(set(head))
    return lost * 4 >= m or (lost >= 2 and lost * n >= m * m)


def _evaluate(keys, score, fields, after):
    if fields is None:
        raw = map(score, keys)
    else:
        raw = (score(x, fields.__getitem__) for x in keys)

    n = len(keys)
    transform = after.post
    if n >= 24:
        head = tuple(islice(raw, 32))
        if (after and head[0] in after and head[-1] in after) or _repeats(head, n):
            transform = after.__getitem__
        raw = head if n <= 32 else chain(head, raw)
    elif after:
        transform = after.__getitem__
    return map(transform, raw)


def _gather(items, known, score, fields, after):
    if len(items) > _BLOCK:
        parts = (_gather(items[i:i + _BLOCK], known, score, fields, after)
                 for i in range(0, len(items), _BLOCK))
        return tuple(chain.from_iterable(parts))
    if len(known) > _BLOCK:
        known.clear()
    get = known.__getitem__
    if known and items[0] in known:
        try:
            return tuple(map(get, items))
        except KeyError:
            pass
    keys = dict.fromkeys(items)
    if known:
        keys = tuple(filterfalse(known.__contains__, keys))
    known.update(zip(keys, _evaluate(keys, score, fields, after)))
    return tuple(map(get, items))


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if values[0] == values[-1] and values.count(values[0]) == n:
        return tuple(range(k))
    if 6 * k <= n:
        # A whole winning band can often fill a short list by itself.
        if n >= 48 and len(set(values[:24])) <= 12:
            high = max(values)
            if values.count(high) >= k:
                start = 0
                winners = []
                for _ in range(k):
                    pos = values.index(high, start)
                    winners.append(pos)
                    start = pos + 1
                return tuple(winners)
        return tuple(nlargest(k, range(n), key=values.__getitem__))
    return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial) if initial else None
    if len(frames) == 1 and len(frames[0][1]) < 16:
        changes, items = frames[0]
        if k and items.count(items[0]) == len(items):
            return (tuple(range(k)),)
        if fields is None:
            values = tuple(map(post, map(score, items)))
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        return (_top(values, k) if k else values,)

    after = _Post()
    after.post = post
    known = {}
    previous = ()
    replies = []
    for changes, items in frames:
        if changes and any(fields[name] != value for name, value in changes):
            fields.update(changes)
            known = {}
            previous = ()
        if not items:
            replies.append(())
            continue
        if items == previous:
            replies.append(answer)
            continue

        n = len(items)
        if len(known) > _BLOCK:
            known.clear()
        if (k or n >= 16) and items[0] == items[-1] and items.count(items[0]) == n:
            if k:
                replies.append(tuple(range(k)))
                continue
            key = items[0]
            if key not in known:
                raw = score(key) if fields is None else score(key, fields.__getitem__)
                known[key] = after[raw]
            previous = items
            answer = values = (known[key],) * n
            replies.append(answer)
            continue

        # Delay indexing the last direct calculation until overlap appears.
        if (not known and previous and len(previous) <= _BLOCK
                and items[0] in previous and items[-1] in previous):
            known.update(zip(previous, values))
        if ((known and items[0] in known and items[-1] in known)
                or (n >= 16 and _repeats(items[:32], n))
                or (n >= 128 and items.count(items[0]) >= 4)):
            values = _gather(items, known, score, fields, after)
        else:
            values = tuple(_evaluate(items, score, fields, after))
        previous = items
        answer = _top(values, k) if k else values
        replies.append(answer)
    return tuple(replies)
