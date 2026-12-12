"""Adaptive, one-batch reuse of pure calls with stable dictionary keys."""

from collections import defaultdict
from itertools import islice
from operator import itemgetter
from time import perf_counter_ns as clock


class _Answers(dict):
    __slots__ = ("fn",)

    def __missing__(self, x):
        answer = self.fn(x)
        self[x] = answer
        return answer


def _finish(fn, rest, prefix, calls):
    answers = [fn(x) for x in rest]
    answers[:0] = prefix
    return answers, calls


def run(fn, items, key=None):
    """Return ordered answers and the number of real calls, including probes."""
    n = len(items)
    if n < 20:
        return [fn(x) for x in items], n

    # Every probe contributes a real answer. The time thresholds are heuristics.
    it = iter(items)
    first = next(it)
    start = clock()
    value = fn(first)
    elapsed = clock() - start
    if n < 128 and elapsed < 250:
        answers = [fn(x) for x in it]
        answers.insert(0, value)
        return answers, n

    out = [value]
    if n >= 128 and elapsed < 550:
        # Avoid repeating an already expensive call just to measure its cost.
        head = list(islice(it, 16))
        start = clock()
        sample = [fn(x) for x in head]
        elapsed = clock() - start
        out.extend(sample)
        if elapsed < (1000 if key is None else 1250):
            return _finish(fn, it, out, n)
    return _reuse(fn, items, key, it, out, elapsed)


def _reuse(fn, items, key, it, out, elapsed):
    n = len(items)
    if key is None:
        memo = _Answers()
        memo.fn = fn
    else:
        # Bind the original item before projecting it. Only a miss calls fn.
        memo = defaultdict(lambda: fn(current))

    # Seed from completed positions only. Allow extra noise for a single
    # measurement when comparing key and lookup costs with direct execution.
    start = clock()
    if len(out) == 1:
        x = items[0]
        memo[x if key is None else key(x)] = out[0]
    else:
        head = items[:len(out)]
        memo.update(zip(head if key is None else map(key, head), out))
    seed_ns = clock() - start
    budget = 2 * elapsed + 400 if len(out) == 1 else elapsed + 200
    if seed_ns > budget:
        return _finish(fn, it, out, n)

    extra = len(out) - len(memo)
    if len(out) > 1 and extra <= 2 and elapsed < 2800:
        # Give periodic keys a second chance before choosing a direct tail.
        head = list(islice(it, min(128, n // 12)))
        sample = [fn(x) for x in head]
        out.extend(sample)
        memo.update(zip(head if key is None else map(key, head), sample))
        extra = len(out) - len(memo)
        if 10 * extra < len(out):
            return _finish(fn, it, out, n)

    # Limit temporary tuples and watch for clusters of colliding distinct keys.
    checked, previous = 0, set()
    block = 16 if len(out) == 1 else 64
    while len(out) < n:
        if len(memo) >= checked + 9:
            added = min(16, len(memo) - checked)
            # Only previously unsampled keys, so repeated hashes here are
            # collisions. A decision to stop caching cannot affect answers.
            recent = set(map(hash, islice(reversed(memo), added)))
            if 2 * len(recent - previous) <= added:
                calls = len(memo) + extra + n - len(out)
                return _finish(fn, items[len(out):], out, calls)
            checked, previous = len(memo), recent
        pos = len(out)
        part = items[pos:pos + block]
        block = 64 if block == 16 else 512
        if key is not None:
            out.extend([memo[key(current := x)] for x in part])
        elif len(part) == 1:
            out.append(memo[part[0]])
        else:
            # Multiple keys yield a tuple of dictionary lookups in input order.
            out.extend(itemgetter(*part)(memo))
    return out, len(memo) + extra
