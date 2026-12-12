"""Compare measured work in bounded sections before continuing a dictionary."""
from collections import defaultdict
from operator import itemgetter
from itertools import islice
from time import perf_counter_ns as tick


class _Memo(dict):
    __slots__ = ("fn",)

    def __missing__(self, key):
        self[key] = result = self.fn(key)
        return result


def _finish(fn, items, prefix, evaluations):
    start = len(prefix)
    # All previous positions already have answers. Avoid another call or key
    # computation for any of them, including the last section before exit.
    tail = [fn(x) for x in items[start:]]
    tail[:0] = prefix
    return tail, evaluations + len(items) - start


def _width(x):
    # A coarse cue about cost, never used to equate values. Only inspect
    # built-ins with a length available without user code.
    kind = type(x)
    if kind is int:
        return max(1, x.bit_length() // 64)
    if kind is tuple or kind is bytes or kind is str or kind is list:
        return len(x)
    return 0


def run(fn, items, key=None):
    """A fresh ordered batch, for deterministic work and stable dictionary keys."""
    n = len(items)
    if n < 32:
        return [fn(x) for x in items], n
    cursor = iter(items)
    first = next(cursor)
    t = tick()
    initial = fn(first)
    first_ns = tick() - t
    out = [initial]
    if first_ns < 800:
        if n < 112 and first_ns < 320:
            tail = [fn(x) for x in cursor]
            tail[:0] = out
            return tail, n
        probe = [next(cursor) for _ in range(16)]
        t = tick()
        part = [fn(x) for x in probe]
        elapsed = tick() - t
        out.extend(part)
        unit = max(1, elapsed // len(probe))
        if unit < (72 if key is None else 106):
            tail = [fn(x) for x in cursor]
            tail[:0] = out
            return tail, n
    else:
        unit = first_ns

    size = len(out)
    t = tick()
    first_key = first if key is None else key(first)
    if ((type(first_key) is int and first_key.bit_length() > 8192) or
            ((type(first_key) is str or type(first_key) is bytes) and len(first_key) > 65536)):
        return _finish(fn, items, out, size)
    if key is None:
        memo = _Memo()
        memo.fn = fn
    else:
        memo = defaultdict(lambda: fn(current))
    memo[first_key] = initial
    if size > 1:
        memo.update(zip(probe if key is None else map(key, probe), part))
    if tick() - t > 1200 + unit * size:
        return _finish(fn, items, out, size)
    extra = size - len(memo)

    width = 24 if size == 1 else 64
    limit = 128 if key is not None or unit < 200 else 256
    width_ceiling = max(32, 3 * _width(first))
    next_check = 16
    while len(out) < n:
        pos = len(out)
        end = min(pos + width, n)
        if (_width(items[end-1]) > width_ceiling or
                _width(items[(pos+end)//2]) > width_ceiling):
            return _finish(fn, items, out, len(memo) + extra)
        before = len(memo)
        t = tick()
        block = items[pos:end]
        if key is not None:
            out.extend([memo[key(current := x)] for x in block])
        elif len(block) == 1:
            out.append(memo[block[0]])
        else:
            out.extend(itemgetter(*block)(memo))
        cost = tick() - t
        if len(out) == n:
            break
        count = len(block)
        misses = len(memo) - before
        # This controls future work only. A single lookup, equality check or
        # user callback can take arbitrarily long before we next observe time.
        expensive = cost > 1500 + max(180, 2 * unit) * count
        barren = (len(out) >= 96 and misses * 16 >= 15 * count and
                  cost > 800 + min(unit, 300) * count and unit < 600)
        if expensive or barren or len(memo) >= 8192:
            return _finish(fn, items, out, len(memo) + extra)
        # Distinct keys can be cheap to hash and still form long chains.
        # Inspect at most 16 distinct keys at geometrically spaced sizes.
        if len(memo) >= next_check:
            recent = set(map(hash, islice(reversed(memo), 16)))
            if len(recent) <= 13:
                return _finish(fn, items, out, len(memo) + extra)
            next_check = 2 * len(memo)
        width = min(limit, width * 4)
    return out, len(memo) + extra
