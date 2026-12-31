"""Count overlapping matches on the union of requested start positions."""

from bisect import bisect_left


def _shift(word):
    """The smallest distance that can separate two starts."""
    p = word.find(word[0], 1)
    while p >= 0:
        if word.startswith(word[p:]):
            return p
        p = word.find(word[0], p + 1)
    return len(word)


def _count(data, word, step, left, right):
    width = len(word)
    # No overlaps are possible, or this slice can hold at most one match.
    if step == width or right - left < width + step:
        return data.count(word, left, right)

    # Each copy of the last 'step' bytes extends a known match by one period.
    unit = word[-step:]
    total = 0
    hit = data.find(word, left, right)
    while hit >= 0:
        total += 1
        block = unit
        while data.startswith(block, hit + width, right):
            hit += len(block)
            total += len(block) // step
            if len(block) < 4096:  # Keep the repeated buffer below 8 KiB.
                block *= 2
        hit = data.find(word, hit + step, right)
    return total


def _single(data, query):
    left, right, word = query
    width = len(word)
    if width == 1 or right - left <= width:
        return data.count(word, left, right)
    # Avoid computing a period for a missing word.
    first = data.find(word, left, right)
    if first < 0:
        return 0
    if first + width == right:
        return 1
    step = _shift(word)
    return 1 + _count(data, word, step, first + step, right)


def _merged(data, batch, right, step, answers):
    left, _, word = batch[0]
    if len(batch) == 1:
        answers[batch[0]] = _count(data, word, step, left, right)
        return

    pad = len(word) - 1
    hit = data.find(word, left, right)
    if hit < 0:
        return
    hits = []
    budget = min(128, len(batch))
    while hit >= 0 and len(hits) < budget:
        hits.append(hit)
        hit = data.find(word, hit + step, right)

    if hit < 0:
        for q in batch:
            answers[q] = bisect_left(hits, q[1] - pad) - bisect_left(hits, q[0])
        return

    # Dense tail. Count each gap between endpoints, starting at the first
    # hit omitted from the sparse list. No earlier start needs scanning.
    prefix = {}
    for a, b, _ in batch:
        prefix[a] = prefix[b - pad] = 0
    cursor, total = hit, len(hits)
    for point in sorted(prefix):
        if point <= hit:
            prefix[point] = bisect_left(hits, point)
        else:
            total += _count(data, word, step, cursor, point + pad)
            prefix[point] = total
            cursor = point
    for q in batch:
        answers[q] = prefix[q[1] - pad] - prefix[q[0]]


def solve(data, requests):
    if not data or not requests:
        return (0,) * len(requests)
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        return (_single(data, requests[0]),) * len(requests)
    answers = dict.fromkeys(requests, 0)
    groups = {}
    for q in answers:
        left, right, word = q
        if right - left >= len(word):
            groups.setdefault(word, []).append(q)

    for word, group in groups.items():
        if len(group) == 1:
            q = group[0]
            answers[q] = _single(data, q)
            continue
        step = _shift(word)
        group.sort()
        pad = len(word) - 1
        # A byte interval [a, b) permits starts in [a, b - pad).
        rest = iter(group)
        batch = [next(rest)]
        right = batch[0][1]
        for q in rest:
            if q[0] > right - pad:
                _merged(data, batch, right, step, answers)
                batch = [q]
                right = q[1]
            else:
                batch.append(q)
                if q[1] > right:
                    right = q[1]
        _merged(data, batch, right, step, answers)

    return tuple(map(answers.__getitem__, requests))
