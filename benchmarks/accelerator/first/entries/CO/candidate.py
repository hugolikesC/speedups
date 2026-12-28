"""Frame-local score compression and stable selection by block maxima."""


def _evaluate(score, post, state, items):
    if state:
        raw = (score(item, state.__getitem__) for item in items)
    else:
        raw = map(score, items)
    if 64 <= len(items) <= 4096:
        raw = tuple(raw)
        if len(set(raw[:32])) < 32:
            levels = set(raw)
            if 4 * len(levels) <= 3 * len(raw):
                outputs = {value: post(value) for value in levels}
                return tuple(map(outputs.__getitem__, raw))
    return tuple(map(post, raw))


def _batch(score, post, state, items, memo, previous, values):
    n = len(items)
    if n < 64 or n > 4096:
        return _evaluate(score, post, state, items), None
    middle = items[n // 2]
    if memo and middle not in memo and items[0] not in memo and items[-1] not in memo:
        memo = None
    if memo is None and previous and 64 <= len(previous) <= 4096 and middle in previous:
        memo = dict(zip(previous, values))
    if memo:
        try:
            return tuple(map(memo.__getitem__, items)), memo
        except KeyError:
            needed = set(items).difference(memo)
    elif len(set(items[:32])) < 32:
        needed = set(items)
        memo = {}
    else:
        return _evaluate(score, post, state, items), None
    if 4 * len(needed) > 3 * n:
        return _evaluate(score, post, state, items), None
    keys = tuple(needed)
    memo.update(zip(keys, _evaluate(score, post, state, keys)))
    result = tuple(map(memo.__getitem__, items))
    return result, memo if len(memo) <= 4096 else None


def _first_hits(values, best, k):
    find = values.index
    positions = []
    i = -1
    for _ in range(k):
        i = find(best, i + 1)
        positions.append(i)
    return tuple(positions)


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if 32 * k <= n:
        width = 16 if 128 * k <= n else 8
        peaks = [max(values[i:i + width]) for i in range(0, n, width)]
        blocks = sorted(range(len(peaks)), key=peaks.__getitem__, reverse=True)[:k]
        best = peaks[blocks[0]]
        if best == peaks[blocks[-1]]:
            # At least k distinct blocks contain a global maximum.
            return _first_hits(values, best, k)
        candidates = []
        for block in sorted(blocks):
            start = block * width
            candidates.extend(range(start, min(start + width, n)))
    else:
        if n >= 64 and values[0] == values[1]:
            best = max(values)
            count = values.count(best)
            if count == n:
                return tuple(range(k))
            if count >= k:
                return _first_hits(values, best, k)
        candidates = list(range(n))
    candidates.sort(key=values.__getitem__, reverse=True)
    return tuple(candidates[:k])


def run(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    memo = previous = values = None
    for changes, items in frames:
        if changes:
            for name, replacement in changes:
                if state[name] != replacement:
                    state.update(changes)
                    memo = previous = values = None
                    break
        if items == previous:
            replies.append(replies[-1])
            continue
        values, memo = _batch(score, post, state, items, memo, previous, values)
        replies.append(_rank(values, k) if k else values)
        previous = items
    return tuple(replies)
