"""Batch counts of overlapping byte strings in half-open windows."""

from bisect import bisect_left, bisect_right
from collections import defaultdict


def _jump(word):
    # With displacement d, word[d] == word[0] and word[-1-d] == word[-1].
    front = word.find(word[0], 1)
    if front < 0:
        return len(word)
    back = word.rfind(word[-1], 0, -1)
    return max(front, len(word) - 1 - back)


def _hits(data, word, lo, hi, jump):
    """Sorted match starts in one envelope, possibly an exact progression."""
    find = data.find
    first = find(word, lo, hi)
    if first < 0:
        return ()
    second = find(word, first + jump, hi)
    if second < 0:
        return (first,)

    # Check for a periodic core. Ignore unrelated bytes before and after it.
    step = second - first
    if first + 16 * step + len(word) <= hi and data.startswith(word, second + step, hi):
        last = data.rfind(word, second, hi)
        end = last + len(word)
        if data.startswith(data[first:end - step], second, end):
            return range(first, last + 1, step)

    hits = [first, second]
    pos = second
    while (pos := find(word, pos + jump, hi)) >= 0:
        hits.append(pos)
    return hits


def _one(data, q):
    left, right, word = q
    if right - left <= len(word):
        return int(data.startswith(word, left, right))
    jump = _jump(word)
    if jump == len(word):
        return data.count(word, left, right)
    return len(_hits(data, word, left, right, jump))


def _answer_group(data, word, group, answers):
    if len(group) == 1:
        q = group[0]
        answers[q] = _one(data, q)
        return

    width = len(word)
    jump = _jump(word)
    lo, hi, _ = group[0]
    work = 0
    for left, right, _ in group:
        if left < lo:
            lo = left
        if right > hi:
            hi = right
        work += right - left - width + 1

    span = hi - lo - width + 1
    if work <= span * (8 if width == 1 else 1):
        for q in group:
            left, right, _ = q
            if jump == width:
                answers[q] = data.count(word, left, right)
            else:
                answers[q] = len(_hits(data, word, left, right, jump))
        return

    hits = _hits(data, word, lo, hi, jump)
    if not hits:
        return
    if isinstance(hits, range):
        # Clip to the verified progression, then subtract its two ranks.
        step = hits.step
        bias = step - 1 - hits.start
        for q in group:
            left, right, _ = q
            a = max(left, hits.start)
            b = min(right - width + 1, hits.stop)
            if a < b:
                answers[q] = (b + bias) // step - (a + bias) // step
    else:
        for q in group:
            left, right, _ = q
            start = bisect_left(hits, left)
            answers[q] = bisect_right(hits, right - width, start) - start


def solve(data, requests):
    if not requests or not data:
        return (0,) * len(requests)
    if len(requests) == 1 or (requests[0] == requests[-1]
                              and requests.count(requests[0]) == len(requests)):
        return (_one(data, requests[0]),) * len(requests)
    answers = dict.fromkeys(requests, 0)
    groups = defaultdict(list)
    for q in answers:
        left, right, word = q
        if right - left == len(word):
            answers[q] = int(data.startswith(word, left))
        elif right - left > len(word):
            groups[word].append(q)
    for word, group in groups.items():
        _answer_group(data, word, group, answers)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))
