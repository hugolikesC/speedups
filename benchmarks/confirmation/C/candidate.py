"""Ordered mapping with exact sharing and batch-local timing decisions."""

from collections import defaultdict
from itertools import islice, repeat
from operator import is_, itemgetter
from time import perf_counter_ns as clock

_BLOCK = 64
_LOW = 90  # Approximate nanoseconds per call. Only scheduling depends on this.


class _Memo(dict):
    __slots__ = ("fn",)

    def __missing__(self, item):
        self[item] = result = self.fn(item)
        return result


def _recurs(part):
    """Look for a recent reference without hashing possibly expensive keys."""
    return any(map(is_, repeat(part[-1]), part[-_BLOCK - 1:-1]))


def _cycle(fn, items, out):
    """Try one short lag. Verify every identity before extending the pattern."""
    last = items[-1]
    for lag in range(1, _BLOCK + 1):
        if items[-1 - lag] is last:
            if all(map(is_, items, islice(items, lag, None))):
                out.extend([fn(x) for x in items[len(out):lag]])
                calls = len(out)
                full, tail = divmod(len(items) - calls, lag)
                pattern = out[-lag:]
                out.extend(pattern * full)
                out.extend(pattern[:tail])
                return out, calls
            break
    return None


def _probe(pair, key):
    """Time two keys. A witnessed collision is a reason to skip indexing."""
    start = clock()
    a, b = pair
    if key is not None:
        a, b = key(a), key(b)
    if hash(a) == hash(b) and a is not b and not (a == b):
        return None
    return clock() - start


def _mapped(fn, source, size):
    result = list(map(fn, source))
    if len(result) != size:
        raise RuntimeError("callback raised StopIteration")
    return result


def run(fn, items, key=None):
    """Return the ordered result list and number of real calls to fn."""
    n = len(items)
    if n < 16:
        return [fn(x) for x in items], n

    rest = iter(items)
    first = next(rest)
    start = clock()
    value = fn(first)
    cost = clock() - start
    if key is None and first is items[1] is items[-1] and all(map(is_, items, repeat(first))):
        return [value] * n, 1
    if cost < 8 * _LOW and n < 128:
        out = [fn(x) for x in rest]
        out.insert(0, value)
        return out, n

    out = [value]
    if cost < 8 * _LOW:
        part = list(islice(rest, 12))
        start = clock()
        work = [fn(x) for x in part]
        cost = (clock() - start) // len(part)
        out.extend(work)

        # On long cheap streams, compare direct loops on disjoint spans.
        if n >= 16384 and cost < _LOW:
            part = list(islice(rest, 128))
            start = clock()
            work = [fn(x) for x in part]
            elapsed = clock() - start
            out.extend(work)
            part = list(islice(rest, 128))
            start = clock()
            work = _mapped(fn, part, 128)
            other = clock() - start
            out.extend(work)
            if other < elapsed:
                out.extend(_mapped(fn, rest, n - len(out)))
                return out, n
            cost = elapsed // 128

        if cost < 2 * _LOW:
            if key is None and n >= 256 and _recurs(items):
                matched = _cycle(fn, items, out)
                if matched is not None:
                    return matched
            else:
                probe = _probe(part[-2:], key) if cost >= _LOW else None
                if probe is None or probe > 2 * cost + 150:
                    tail = [fn(x) for x in rest]
                    tail[:0] = out
                    return tail, n
    return _blocks(fn, items, key, out, cost)


def _blocks(fn, items, key, out, cost):
    n = len(items)
    i = calls = len(out)
    if key is None:
        memo = _Memo()
        memo.fn = fn
    else:
        # The projection binds the original row before a miss can call fn.
        memo = defaultdict(lambda: fn(current))

    # Only seed from completed positions. Their calls are already counted.
    reuse = cost >= _LOW
    if reuse:
        x = items[0]
        start = clock()
        memo[x if key is None else key(x)] = out[0]
        reuse = clock() - start < cost + 500
        if reuse and i > 1:
            head = items[1:i]
            memo.update(zip(head if key is None else [key(x) for x in head], out[1:]))
            reuse = clock() - start < cost * i + 800

    width = _BLOCK
    while i < n:
        if not reuse:
            # Widen direct stretches while keeping chances to detect a change.
            width = min(max(width, 128), max(192, n // 5))
            if n - i <= width + _BLOCK:
                break
            part = items[i:i + width]
            start = clock()
            work = [fn(x) for x in part]
            cost = (clock() - start) // width
            out.extend(work)
            i += width
            calls += width
            reuse = cost >= 4 * _LOW or (key is None and _recurs(part))
            if not reuse and cost >= 2 * _LOW:
                tail = part[-16:]
                before = len(memo)
                start = clock()
                memo.update(zip(tail if key is None else [key(x) for x in tail], work[-16:]))
                reuse = len(memo) - before < 14 and clock() - start < 16 * cost
            width = _BLOCK if reuse else width * 2
            continue

        part = items[i:i + width]
        probe = _probe(part[-2:], key) if len(part) >= 16 else 0
        if probe is None or probe > 3 * cost + 1500:
            break
        before = len(memo)
        start = clock()
        if key is not None:
            out.extend([memo[key(current := x)] for x in part])
        elif len(part) == 1:
            out.append(memo[part[0]])
        else:
            out.extend(itemgetter(*part)(memo))
        elapsed = clock() - start
        added = len(memo) - before
        calls += added
        i += len(part)
        sparse = 6 * added >= 5 * width
        if sparse and probe > 1500 and 2 * probe * width > elapsed:
            break
        reuse = elapsed < (3 * cost + 2 * _LOW) * width and not (
            sparse and (cost < 4 * _LOW or elapsed < 4 * _LOW * width))
        width = min(768, 8 * width)
    if i < n:
        out.extend([fn(x) for x in items[i:]])
        calls += n - i
    return out, calls
