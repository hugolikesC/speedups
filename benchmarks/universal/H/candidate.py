"""Ordered evaluation with a conservative, batch-local reuse policy."""
from itertools import islice
from time import perf_counter_ns as _clock


class _SlowLookup(Exception):
    """Private signal to end a block on a very slow miss."""


class _Values(dict):
    """Use the dictionary's C lookup for hits on unprojected input."""
    __slots__ = ("fn", "hashes", "uncached", "sample", "deadline", "cut")

    def __missing__(self, item):
        start = _clock()
        if start > self.deadline:
            self.cut = (self.fn(item),)
            raise _SlowLookup
        if self.sample is None:
            value = self.fn(item)
            self.sample = _clock() - start
        else:
            value = self.fn(item)

        # A miss sharing a full hash with a stored key is a real collision.
        # Do not grow a collision chain while finishing the current block.
        h = hash(item)
        if h in self.hashes:
            self.uncached += 1
        else:
            self.hashes.add(h)
            self[item] = value
        return value


def _finish(fn, source, prefix, calls):
    """Evaluate the untouched suffix. The prefix already counts its real calls."""
    tail = [fn(x) for x in source]
    calls += len(tail)
    if len(prefix) > len(tail):
        prefix.extend(tail)
        return prefix, calls
    tail[:0] = prefix
    return tail, calls


def run(fn, items, key=None):
    """Return (answers, calls) for pure work with interchangeable equal keys."""
    n = len(items)
    if n <= 128:
        return [fn(x) for x in items], n

    # Very cheap calls should never pay for a projection or dictionary.
    source = iter(items)
    start = _clock()
    first = fn(next(source))
    initial = _clock() - start
    if initial < (450 if n < 256 else 180):
        tail = [fn(x) for x in source]
        tail.insert(0, first)
        return tail, n

    # Confirm on actual new positions to reduce sensitivity to a cold first call.
    count = 3 if initial > 1500 else 7
    sample = islice(source, count)
    start = _clock()
    answers = [fn(x) for x in sample]
    cost = (_clock() - start) // count
    answers.insert(0, first)
    floor = 130 if key is None else 235
    if cost < (320 if n < 256 else floor):
        return _finish(fn, source, answers, len(answers))
    return _reuse(fn, items, key, source, answers, cost)


def _reuse(fn, items, key, source, out, cost):
    n = len(items)
    calls = len(out)
    plain = key is None
    cache = _Values() if plain else {}

    # Price one key before indexing the other already evaluated positions.
    start = _clock()
    if plain:
        cache[items[0]] = out[0]
    else:
        cache[key(items[0])] = 0
    if _clock() - start > 3 * cost + 300:
        return _finish(fn, source, out, calls)
    if plain:
        cache.update(zip(items[1:calls], out[1:calls]))
    else:
        for i in range(1, calls):
            cache[key(items[i])] = i
    if _clock() - start > cost * calls * (1.6 if plain else 0.8) + 325:
        return _finish(fn, source, out, calls)
    hashes = set(map(hash, cache))
    if len(hashes) != len(cache):
        return _finish(fn, source, out, calls)
    if plain:
        cache.fn, cache.hashes, cache.uncached = fn, hashes, 0
        cache.cut = None
        mapped = map(cache.__getitem__, source)

    # Grow cautiously. A weak trial can jump to direct evaluation and retry
    # the same cache at most twice, ending the search around the midpoint.
    size = 8
    cap = (64 if n >= 1536 else 32) if plain else 16
    budget = max(16, min(640, n * cost // (2350 if n < 512 else 4700)))
    weak = review = 0
    retries = 2
    while len(out) < n:
        pos = len(out)
        width = min(size, n - pos)
        previous = calls
        measured = None
        allowance = int(cost * width * (1.8 if plain else 1.55)) + 750
        start = _clock()
        if plain:
            before = len(cache)
            cache.sample = None
            cache.deadline = start + allowance
            try:
                out.extend(islice(mapped, width))
            except _SlowLookup:
                if cache.cut is None:
                    raise
                out.extend(cache.cut)
                calls += len(cache) - before + cache.uncached + 1
                break
            # map treats StopIteration from user code as end of input.
            if len(out) != pos + width:
                raise RuntimeError("callback raised StopIteration")
            calls += len(cache) - before + cache.uncached
            if cache.uncached:
                break
            measured = cache.sample
        else:
            # Store output positions. A fresh position cannot equal an old
            # index, even when the answer itself is None or another false value.
            for i, item in enumerate(islice(source, width), pos):
                token = key(item)
                j = cache.setdefault(token, i)
                if j < i:
                    out.append(out[j])
                    continue
                calls += 1
                tick = _clock()
                if tick - start > allowance:
                    out.append(fn(item))
                    return _finish(fn, source, out, calls)
                if measured is None:
                    out.append(fn(item))
                    measured = _clock() - tick
                    if measured < 150 or measured * 3 < cost:
                        return _finish(fn, source, out, calls)
                else:
                    out.append(fn(item))
                h = hash(token)
                if h in hashes:
                    return _finish(fn, source, out, calls)
                hashes.add(h)

        if len(out) == n:
            return out, calls
        elapsed = _clock() - start
        hits = width - (calls - previous)
        # Notice slower keys, falling callback costs or too many misses.
        if elapsed > allowance:
            break
        if measured is not None and 2 * hits <= width:
            if measured * 3 < cost or elapsed > max(300, measured * 1.55) * width + 800:
                break
        # A run of hits can mask a shift to cheaper work. Compare an expensive
        # lookup block with fresh direct calls, never replaying any position.
        if (4 * hits >= 3 * width and elapsed > 195 * width
                and len(out) >= review and n - len(out) >= 8):
            fresh = islice(source, 4)
            tick = _clock()
            values = [fn(x) for x in fresh]
            direct = _clock() - tick
            out.extend(values)
            calls += 4
            if elapsed * 4 > width * direct * 1.1:
                break
            review = len(out) + 64

        if hits * 8 < width or (elapsed > cost * width * 1.25 and hits * cost < width * 90):
            weak += width
            if weak >= 24 and elapsed < width * max(205, cost // 2):
                break
            if weak >= budget and cost < 1650:
                if not retries or len(out) >= n // 2 or n < 512 or cost < 185:
                    break
                if len(out) >= n // 3:
                    retries = 1
                gap = n // (retries + 1) - len(out)
                out.extend([fn(x) for x in islice(source, gap)])
                calls += gap
                retries -= 1
                weak = 0
                size = 16
                budget = 16
                if plain and items[len(out)] in cache:
                    if not _copy_run(items, source, out, cost):
                        break
                continue
        else:
            weak = 0
        size = min(2 * size, cap)
    return _finish(fn, source, out, calls)


def _copy_run(items, source, out, cost):
    """At a retry point, an earlier slice can match even across a cache gap."""
    lag = len(out)
    width = 8
    n = len(items)
    while len(out) < n:
        i = len(out)
        w = min(width, n - i, lag)
        j = i - lag
        start = _clock()
        match = items[j:j + w] == items[i:i + w]
        if match:
            out.extend(out[j:j + w])
            next(islice(source, w - 1, w))
        if _clock() - start > cost * w + 500:
            return False
        if not match:
            break
        width = min(64, width * 2)
    return True
