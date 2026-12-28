"""First-job mapping with a recurring batch and certified rank cutoffs."""

from functools import cache
from math import isqrt


class _Reads(dict):
    """Record one copy of each field used by the current item cache."""

    def __missing__(self, name):
        value = self.fields[name]
        self[name] = value
        return value


def _leaders(values, k, previous=None):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    if n < 48 or n < 8 * k:
        return tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:k])

    # Any k positions give a lower bound on the kth score. Use two sets
    # of witnesses independently, since their positions can overlap.
    sample = sorted(values[::isqrt(n // k)], reverse=True)
    cutoff = sample[k - 1]
    if sample[0] == sample[-1] and values.count(cutoff) == n:
        return tuple(range(k))
    if previous is not None:
        cutoff = max(cutoff, min(map(values.__getitem__, previous)))

    # Only strictly higher scores need sorting. At the boundary, each
    # index search resumes just after the preceding match.
    high = [i for i, v in enumerate(values) if v > cutoff]
    high.sort(key=values.__getitem__, reverse=True)
    if len(high) >= k:
        return tuple(high[:k])
    start = 0
    while len(high) < k:
        pos = values.index(cutoff, start)
        high.append(pos)
        start = pos + 1
    return tuple(high)


def _single(score, post, fields, items):
    if fields:
        def compute(x):
            return score(x, fields.__getitem__)
    else:
        compute = score
    if len(items) >= 16:
        prefix = items[:48]
        if 4 * len(set(prefix)) <= 3 * len(prefix):
            project = cache(lambda x: post(compute(x)))
            return tuple(map(project, items))
    return tuple(map(post, map(compute, items)))


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    if len(frames) == 1:
        changes, items = frames[0]
        fields.update(changes)
        values = _single(score, post, fields, items)
        return (_leaders(values, k) if k else values,)

    reads = _Reads()
    reads.fields = fields
    finish = cache(lambda raw: post(raw))
    if fields:
        project = cache(lambda x: finish(score(x, reads.__getitem__)))
    else:
        project = cache(lambda x: finish(score(x)))

    # Promote only an observed repeat. Unrelated single-use batches leave
    # this snapshot alone, even if they change and later restore its fields.
    pinned_items = pinned_values = pinned_reply = None
    saved = {}
    differences = 0
    last_items = last_values = last_reply = None
    answers = []
    for changes, items in frames:
        if changes:
            discard = False
            for name, value in changes:
                old = fields[name]
                if old == value:
                    continue
                fields[name] = value
                if name in reads:
                    discard = True
                expected = saved.get(name)
                if expected is not None:
                    differences += (old == expected) - (value == expected)
            if discard:
                reads.clear()
                project.cache_clear()
                last_items = None

        if not items:
            answers.append(())
            continue
        if not differences and items == pinned_items:
            answers.append(pinned_reply)
            continue
        if items == last_items:
            pinned_items, pinned_values, pinned_reply = items, last_values, last_reply
            saved = reads.copy()
            differences = 0
            answers.append(last_reply)
            continue

        values = tuple(map(project, items))
        if not k:
            reply = values
        elif values == last_values:
            reply = last_reply
        elif values == pinned_values:
            reply = pinned_reply
        else:
            previous = last_reply if last_values and len(values) == len(last_values) else None
            reply = _leaders(values, k, previous)
        last_items, last_values, last_reply = items, values, reply
        answers.append(reply)
    return tuple(answers)
