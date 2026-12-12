"""Choose between computing and reusing pure, shareable results in one batch."""
from collections import defaultdict
from itertools import islice
from time import perf_counter_ns as _clock


class _Memo(dict):
    """An identity key is itself the original argument on a miss."""
    __slots__ = ("fn",)

    def __missing__(self, item):
        answer = self.fn(item)
        self[item] = answer
        return answer


def _direct(fn, it, out, calls):
    tail = [fn(x) for x in it]
    calls += len(tail)
    tail[:0] = out
    return tail, calls


def _watch(fn, it, out, n):
    """Compute directly until a slow block justifies another look at reuse."""
    for start in range(len(out), n, 256):
        t = _clock()
        out.extend(map(fn, islice(it, 256)))
        elapsed = _clock() - t
        # A callback raising StopIteration would otherwise end map silently.
        if len(out) != min(start + 256, n):
            raise RuntimeError("callback raised StopIteration")
        if elapsed > 32_000 and n - len(out) > 64:
            return elapsed / 256
    return None


def _reuse(fn, key, it, out, n, memo, direct, estimate):
    """At every boundary the exact call count is direct + len(memo)."""
    # Estimated nanoseconds per call and lookup, and whether observed
    # savings paid for lookups in the sample.
    price, lookup, paid = estimate
    get = memo.get
    missing = object()
    if key is not None:
        # A synchronous defaultdict miss must receive the original record.
        memo.default_factory = lambda: fn(current)
    limit = 96 if lookup > 165 else 512
    step = min(n - len(out), max(64, min(limit, n // 8)))
    many_misses = retried = False
    while step:
        before = len(memo)
        end = len(out) + step
        t = _clock()
        if many_misses:
            # Avoid a Python factory call on every miss.
            for item in islice(it, step):
                k = item if key is None else key(item)
                value = get(k, missing)
                if value is missing:
                    value = fn(item)
                    memo[k] = value
                out.append(value)
        elif key is None:
            out.extend(map(memo.__getitem__, islice(it, step)))
            if len(out) != end:
                raise RuntimeError("callback raised StopIteration")
        else:
            for current in islice(it, step):
                out.append(memo[key(current)])
        elapsed = _clock() - t
        if end == n:
            break

        misses = len(memo) - before
        slow = elapsed > 2.25 * price * step
        if len(memo) >= 8 and (slow or (misses > step / 2 and elapsed > 900 * step)):
            # This probe only changes the policy. Hashes never identify hits.
            recent = islice(reversed(memo), 8)
            if len(set(map(hash, recent))) <= 2:
                return _direct(fn, it, out, len(memo) + direct)

        sparse = misses > 0.9 * step and not paid
        cheap = price < 160 or elapsed < 140 * step
        costly = price < 1.8 * lookup or elapsed > 1.4 * price * step
        if (slow and misses > step / 2) or (sparse and (cheap or costly)):
            if retried or not cheap or n - end < 512 or lookup > 160:
                return _direct(fn, it, out, len(memo) + direct)
            changed = _watch(fn, it, out, n)
            direct += len(out) - end
            if changed is None:
                break
            # Allow one fresh trial after a slower direct block.
            retried = paid = True
            many_misses = False
            price = changed
            step = min(n - len(out), 256)
            continue
        many_misses = misses > 0.45 * step
        paid = False
        step = min(n - end, step * 2, 1024)
    return out, len(memo) + direct


def run(fn, items, key=None):
    """Return ordered answers and the number of fn calls. See README.md."""
    n = len(items)
    if n < 8:
        return [fn(x) for x in items], n
    it = iter(items)
    first = next(it)
    t = _clock()
    first_value = fn(first)
    price = _clock() - t
    if n < 128 and price < 270:
        tail = [fn(x) for x in it]
        tail.insert(0, first_value)
        return tail, n

    out = [first_value]
    if n >= 128 and price < 340:
        # A short direct block can rule out even paying for key projection.
        width = min(32, max(8, n // 64))
        t = _clock()
        block = [fn(x) for x in islice(it, width)]
        elapsed = _clock() - t
        out.extend(block)
        if elapsed < 50 * width + 150:
            if n < 512:
                return _direct(fn, it, out, len(out))
            if _watch(fn, it, out, n) is None:
                return out, n

    if key is None:
        memo = _Memo()
        memo.fn = fn
    else:
        memo = defaultdict()
    direct = len(out)
    if direct == 1:
        # The first answer becomes a cache entry and counts there once.
        t = _clock()
        k = first if key is None else key(first)
        memo[k] = first_value
        if n < 128:
            if _clock() - t > max(price * 2, 1300):
                return _direct(fn, it, out, 1)
            return _reuse(fn, key, it, out, n, memo, 0, (price, 0, True))
        costs = {k: price}
        direct = 0
    else:
        costs = {}

    # Price hits by the measured cost of their own first cached evaluation.
    get = memo.get
    missing = object()
    width = min(24, max(6, n // 160))
    lookup = work = saved = hits = 0
    for item in islice(it, width):
        t = _clock()
        k = item if key is None else key(item)
        answer = get(k, missing)
        start = _clock()
        if answer is missing:
            answer = fn(item)
            duration = _clock() - start
            costs[k] = duration
            memo[k] = answer
            work += duration
        else:
            saved += costs[k]
            hits += 1
        lookup += start - t
        out.append(answer)

    price = (work + saved) / width
    paid = saved > lookup
    # A high mean can come from unique calls. Compare the mean hit cost
    # with half the mean miss cost, without dividing by an empty count.
    misses = width - hits
    cheap_hits = hits >= max(2, width // 8) and 2 * saved * misses < work * hits
    if not paid and (work + saved < 1.2 * lookup or cheap_hits):
        if price >= 180 or n - len(out) < 512 or lookup > 180 * width:
            return _direct(fn, it, out, direct + len(memo))
        start = len(out)
        changed = _watch(fn, it, out, n)
        direct += len(out) - start
        if changed is None:
            return out, direct + len(memo)
        price = changed

    return _reuse(fn, key, it, out, n, memo, direct, (price, lookup / width, paid))
