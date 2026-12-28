"""Index a stage only after seeing evidence of reuse in the current job."""

from itertools import filterfalse


def _stage(keys, compute, saved):
    """Keep the last vector pair and, when useful, one bounded index."""
    previous, answers, index = saved
    n = len(keys)
    if n < 16 or n > 4096:
        return keys, compute(keys), index

    # Test a real key. No sampling calls to either callback.
    middle = keys[n // 2]
    if not index or (middle not in index and keys[0] not in index and keys[-1] not in index):
        if len(previous) <= min(4 * n, 4096) and middle in previous:
            # Even a previous direct pass can supply a complete index.
            index = dict(zip(previous, answers))
        else:
            count = keys.count(middle)
            if count == 1:
                return keys, compute(keys), index
            if count == n:
                return keys, compute((middle,)) * n, index
            index = None

    if index:
        try:
            return keys, tuple(map(index.__getitem__, keys)), index
        except KeyError:
            pass
        missing = tuple(filterfalse(index.__contains__, dict.fromkeys(keys)))
    else:
        missing = tuple(dict.fromkeys(keys))

    # One lucky match can mislead the probe. Charge a scatter pass only
    # when at least a quarter of the calls would disappear.
    if 4 * len(missing) > 3 * n:
        return keys, compute(keys), None
    fresh = compute(missing)
    if index:
        index.update(zip(missing, fresh))
    else:
        index = dict(zip(missing, fresh))
    result = tuple(map(index.__getitem__, keys))
    return keys, result, index if len(index) <= 4096 else None


def _rank(values, k):
    if k == 1:
        return (values.index(max(values)),)
    if k <= 32 and k * 8 <= len(values):
        best = max(values)
        if values.count(best) >= k:
            # Disjoint forward searches preserve the first k tied positions.
            positions = []
            start = 0
            for _ in range(k):
                pos = values.index(best, start)
                positions.append(pos)
                start = pos + 1
            return tuple(positions)
    order = sorted(range(len(values)), key=values.__getitem__, reverse=True)
    return tuple(order[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    if not initial and len(frames) == 1 and len(frames[0][1]) < 16:
        values = tuple(map(post, map(score, frames[0][1])))
        return (_rank(values, k) if k else values,)

    fields = dict(initial) if initial else None
    source = projection = ((), (), None)

    def finish(raw):
        return tuple(map(post, raw))

    def compose(items):
        nonlocal projection
        if fields is None:
            raw = tuple(map(score, items))
        else:
            raw = tuple(score(x, fields.__getitem__) for x in items)
        if raw != projection[0]:
            projection = _stage(raw, finish, projection)
        return projection[1]

    replies = []
    reply = ranked = ()
    for changes, items in frames:
        for name, value in changes:
            if fields[name] != value:
                fields[name] = value
                source = ((), (), None)
        if not items:
            replies.append(())
            continue
        if items != source[0]:
            source = _stage(items, compose, source)
            values = source[1]
            if not k:
                reply = values
            elif values != ranked:
                reply = _rank(values, k)
                ranked = values
        replies.append(reply)
    return tuple(replies)
