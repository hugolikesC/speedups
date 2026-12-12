"""One-pass, batch-local reuse for pure functions. Python 3.10+."""
from itertools import islice
from time import perf_counter_ns


class _Answers(dict):
    """With no projection, the lookup key is the original argument."""

    __slots__ = ("fn",)

    def __missing__(self, item):
        value = self.fn(item)
        self[item] = value
        return value


def run(fn, items, key=None):
    """Return the ordered answers and the exact number of calls to fn.

    Equal dictionary keys must imply interchangeable, immutable answers.
    The optional projection must be pure, total and stable. Timing affects
    only the choice to reuse an answer, never the equivalence test.
    """
    n = len(items)
    if n < 16:
        return [fn(x) for x in items], n

    # A first real call can rule out indexing before even hashing a key.
    # Cost estimates are nanoseconds. The fixed startup terms are
    # spread across the batch to discourage sampling tiny, cheap jobs.
    clock = perf_counter_ns
    source = iter(items)
    first = next(source)
    start = clock()
    answer = fn(first)
    initial = clock() - start
    lookup = 20 if key is None else 42
    if initial < lookup + 40 + 7000 // n:
        rest = [fn(x) for x in source]
        rest.insert(0, answer)
        return rest, n

    # Time only necessary misses during the next seven positions. The new
    # local table doubles as a private sentinel, so None is an ordinary hit.
    cache = _Answers()
    cache.fn = fn
    get = cache.get
    out = [answer]
    measured = 0
    start = clock()
    cache[first if key is None else key(first)] = answer
    for x in islice(source, 7):
        k = x if key is None else key(x)
        value = get(k, cache)
        if value is cache:
            t = clock()
            value = fn(x)
            measured += clock() - t
            cache[k] = value
        out.append(value)
    pilot = clock() - start
    samples = len(cache) - 1
    unit = max(10, (measured // samples if samples else initial) - 40)

    # One cold timing can overstate the cost of a repeated operation.
    # Price eight fresh positions directly in that uncertain regime.
    direct = 0
    if samples < 2 and unit < 1500 and n >= 48:
        part = islice(source, 8)
        t = clock()
        probe = [fn(x) for x in part]
        unit = max(10, (clock() - t) // 8 - 18)
        direct = len(probe)
        out.extend(probe)

    remaining = n - len(out)
    # Let the trial spend about one tenth of the estimated direct cost.
    # This guides the next block size. It cannot bound actual latency.
    budget = n * unit // 10
    limit = min(384, max(128, budget // 64))
    spent = 0
    size = 32
    worth_trying = (pilot - measured < 8 * (300 + unit // 2)
                    and unit >= lookup + 14 + 2500 // n)
    while remaining and worth_trying:
        count = min(remaining, size)
        part = source if count == remaining else islice(source, count)
        before = len(cache)
        start = clock()
        if key is None:
            out.extend([cache[x] for x in part])
        else:
            for x in part:
                k = key(x)
                value = get(k, cache)
                if value is cache:
                    value = fn(x)
                    cache[k] = value
                out.append(value)
        elapsed = clock() - start
        remaining -= count

        # Charge the higher of measured and estimated excess time.
        # Successful blocks repay earlier losses up to the initial budget.
        misses = len(cache) - before
        model = count * lookup + 60 * misses - (count - misses) * unit
        loss = max(model, elapsed - count * unit - 250)
        spent = max(0, spent + loss)
        if spent >= budget or loss > count * (180 + unit // 2):
            break
        size = min(size * 3, limit)
        if loss > 0:
            size = min(size, (budget - spent) * count // loss)
            if size < 12:
                break

    # No restarts. Every cached insertion corresponds to one real call.
    if remaining:
        rest = [fn(x) for x in source]
        rest[:0] = out
        return rest, len(cache) + direct + remaining
    return out, len(cache) + direct
