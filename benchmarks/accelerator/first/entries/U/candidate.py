"""Bounded first-use sharing and exact prefix filtering for positional ranks."""

from itertools import chain, compress, islice, repeat
from operator import gt


_BLOCK = 2048


def _share(values, saved):
    # A guess about work only. Every reuse still checks the actual integer.
    if saved and values and values[0] in saved and values[-1] in saved:
        return True
    if len(values) < 12:
        return False
    prefix = values[:64] if len(values) >= 512 else values[:32]
    return len(set(prefix)) + 2 <= len(prefix)


def _evaluate(items, score, post, fields, answers, projections):
    if _share(items, answers):
        keys = dict.fromkeys(items)
        if answers:
            keys = tuple(x for x in keys if x not in answers)
            if not keys:
                return tuple(map(answers.__getitem__, items))
        grouped = True
    else:
        keys = items
        grouped = False

    # Raw values are actual first-stage results, including the prefix sample.
    if fields:
        raw = [score(x, fields.__getitem__) for x in keys]
    else:
        raw = list(map(score, keys))

    if _share(raw, projections):
        for value in dict.fromkeys(raw):
            if value not in projections:
                projections[value] = post(value)
        out = map(projections.__getitem__, raw)
    else:
        out = map(post, raw)

    if grouped:
        answers.update(zip(keys, out))
        result = tuple(map(answers.__getitem__, items))
    else:
        result = tuple(out)
    if len(answers) > _BLOCK:
        answers.clear()
    if len(projections) > _BLOCK:
        projections.clear()
    return result


def _top(values, k):
    n = len(values)
    if k == 1:
        return (values.index(max(values)),)
    lookup = values.__getitem__
    if n >= 256 and 16 * k <= n:
        # The prefix already beats all tail ties at its kth score.
        p = max(64, 4 * k)
        best = sorted(range(p), key=lookup, reverse=True)[:k]
        above = map(gt, islice(values, p, None), repeat(values[best[-1]]))
        best.extend(compress(range(p, n), above))
        best.sort(key=lookup, reverse=True)
        return tuple(best[:k])
    return tuple(sorted(range(n), key=lookup, reverse=True)[:k])


def _long_rank(blocks, k):
    # Keep up to k per block. Trim at 2k so a large k does not cause
    # repeated full sorts for each small addition.
    pool = []
    start = 0
    for values in blocks:
        ids = _top(values, k) if k < len(values) else range(len(values))
        pool.extend((values[i], -start - i) for i in ids)
        start += len(values)
        if len(pool) >= 2 * k:
            pool.sort(reverse=True)
            del pool[k:]
    pool.sort(reverse=True)
    return tuple(-position for _, position in pool[:k])


def run(score, post, k, payload):
    initial, frames = payload
    if not frames:
        return ()
    fields = dict(initial)
    answers = {}
    projections = {}
    replies = []
    previous = None
    for changes, items in frames:
        if changes:
            for name, value in changes:
                if fields[name] != value:
                    fields.update(changes)
                    answers.clear()
                    previous = None
                    break
        if items == previous:
            replies.append(replies[-1])
            continue

        n = len(items)
        if n <= _BLOCK:
            if n < 12:
                if fields:
                    values = tuple(post(score(x, fields.__getitem__)) for x in items)
                else:
                    values = tuple(map(post, map(score, items)))
            else:
                values = _evaluate(items, score, post, fields, answers, projections)
            reply = _top(values, k) if k else values
        else:
            blocks = (_evaluate(items[i:i + _BLOCK], score, post, fields,
                                answers, projections)
                      for i in range(0, n, _BLOCK))
            reply = _long_rank(blocks, k) if k else tuple(chain.from_iterable(blocks))
        replies.append(reply)
        previous = items
    return tuple(replies)
