"""Stable selection by block maxima, with optional job-local score reuse."""

from functools import lru_cache


def _first_equal(values, best, k):
    # Called only with a certificate that at least k copies exist.
    find = values.index
    result = []
    start = 0
    for _ in range(k):
        pos = find(best, start)
        result.append(pos)
        start = pos + 1
    return tuple(result)


def _rank(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)

    if n >= 64 * k:
        # Balance the number of blocks against the size of k whole blocks.
        width = 2 << ((n // k).bit_length() // 2)
        maxima = [max(values[i:i + width]) for i in range(0, n, width)]
        best = max(maxima)
        if maxima.count(best) >= k:
            return _first_equal(values, best, k)

        blocks = sorted(range(len(maxima)), key=maxima.__getitem__, reverse=True)[:k]
        positions = []
        for block in sorted(blocks):
            start = block * width
            positions.extend(range(start, min(start + width, n)))
    else:
        if n >= 8 * k:
            best = max(values)
            if values.count(best) >= k:
                return _first_equal(values, best, k)
        positions = list(range(n))

    positions.sort(key=values.__getitem__, reverse=True)
    return tuple(positions[:k])


def _sample(items):
    if len(items) < 24:
        return None
    sample = items if len(items) <= 96 else items[:48] + items[-48:]
    keys = set(sample)
    if 8 * (len(sample) - len(keys)) >= len(sample):
        return keys
    return None


def _sparse_top(items, keys, grade, k):
    # The sample alone cannot exclude an unseen winner in the middle.
    if len(keys) * max(8, k) > len(items):
        return None
    if not keys.issuperset(items):
        return None
    domain = tuple(keys)
    scores = tuple(map(grade, domain))
    best = max(scores)
    tied = scores.count(best)
    if tied == len(domain):
        return tuple(range(k))
    if tied == 1:
        winner = domain[scores.index(best)]
        if k == 1 or items.count(winner) >= k:
            return _first_equal(items, winner, k)
    return None


def _memo(score, post, state):
    if state:
        def grade(item):
            return post(score(item, state.__getitem__))
    else:
        def grade(item):
            return post(score(item))
    return lru_cache(maxsize=1024)(grade)


def run(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    previous = None
    memo = None
    for changes, items in frames:
        if changes:
            state.update(changes)
            if memo is not None:
                memo.cache_clear()
        elif items == previous:
            answers.append(answers[-1])
            continue

        previous = items
        if k and len(items) == 1:
            answers.append((0,))
            continue

        keys = _sample(items)
        if keys:
            if len(keys) == 1 and items.count(items[0]) == len(items):
                if k:
                    answers.append(tuple(range(k)))
                else:
                    x = items[0]
                    value = post(score(x, state.__getitem__) if initial else score(x))
                    answers.append((value,) * len(items))
                continue
            if memo is None:
                memo = _memo(score, post, state)
            if k and len(keys) > 1:
                result = _sparse_top(items, keys, memo, k)
                if result is not None:
                    answers.append(result)
                    continue
            values = tuple(map(memo, items))
        elif initial:
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        else:
            values = tuple(map(post, map(score, items)))
        answers.append(_rank(values, k) if k else values)

    return tuple(answers)
