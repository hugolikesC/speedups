"""Ordered, per-batch reuse for pure callbacks, with periodic cost checks."""
from time import perf_counter_ns as _clock


def _remember(memo, items, answers, key, start, stop, budget):
    """Index completed positions, stopping early if keys become expensive."""
    width = 8 if stop <= 32 else 16
    while stop > start:
        left = max(start, stop - width)
        xs, ys = items[left:stop], answers[left:stop]
        t = _clock()
        memo.update(zip(xs if key is None else map(key, xs), ys))
        elapsed = _clock() - t
        if elapsed > budget * len(xs) + 1000:
            return elapsed / len(xs)
        width = min(64, 2 * width)
        stop = left
    return 0


def run(fn, items, key=None):
    """Return ordered answers and the number of real calls to fn.

    Equal dictionary keys must imply interchangeable, immutable answers.
    A supplied projection must be pure and total. Even with a projection,
    fn receives the original item. Cost thresholds use nanoseconds.
    """
    n = len(items)
    if n <= 8:
        return [fn(x) for x in items], n

    # A costly callback warrants trying reuse immediately. For cheap ones,
    # average a short prefix to reduce the influence of clock noise.
    t = _clock()
    first = fn(items[0])
    direct = _clock() - t
    out = [first]
    pos = 1
    if direct < 320:
        if n < 144:
            out.extend([fn(x) for x in items[1:]])
            return out, n
        prefix = items[1:32]
        t = _clock()
        values = [fn(x) for x in prefix]
        direct = (_clock() - t) / len(prefix)
        out.extend(values)
        pos = 32
    calls = pos

    memo = {}
    base_cost = 30 if key is None else 65
    floor = base_cost
    reuse = hot = False
    if direct >= floor:
        t = _clock()
        memo[items[0] if key is None else key(items[0])] = first
        price = _clock() - t
        if price > max(1750, 2 * direct):
            floor = price
        elif pos == 1:
            reuse = True
        else:
            price = _remember(memo, items, out, key, 1, pos, direct)
            if price:
                floor = price
            else:
                reuse = len(memo) < pos or direct >= 250
                hot = len(memo) <= pos // 2

    lookup, get, append = memo.__getitem__, memo.get, out.append
    absent = object()
    width = 10 if pos == 1 else 32
    hot_limit = 160 if key is None else 64
    interval = 128
    idle = 0
    hot_time = 0
    credit = 0
    last_rate = direct
    while pos < n:
        trial = False
        if not reuse:
            # Align probes with short block boundaries. Keep checking callback
            # costs even as repeated all-miss trials grow farther apart.
            if direct >= floor:
                step = min(interval, 256)
            else:
                # After expensive keys, watch for a change in callback cost.
                step = 96 if floor > 100 else 512
            end = min(n, pos + step - pos % step)
            if end - pos < 48:
                end = min(n, end + step)
            if n - end < 64:
                end = n
            block = items[pos:end]
            previous = direct
            t = _clock()
            if direct < 26:
                out.extend(map(fn, block))
                if len(out) != end:  # map would otherwise swallow StopIteration.
                    raise RuntimeError("callback raised StopIteration")
            else:
                out.extend([fn(x) for x in block])
            direct = (_clock() - t) / len(block)
            calls += len(block)
            pos = end
            if pos == n:
                break
            jump = direct >= max(125, 2 * previous)
            if direct < floor:
                if not jump:
                    interval = 512
                    idle += len(block)
                    if direct < base_cost or idle < 512 or idle * direct < 96 * floor:
                        continue
                # A new phase can have cheaper keys than the previous one.
                idle = 0
                price = _remember(memo, items, out, key, pos - 4, pos, direct)
                if price:
                    floor = price
                    continue
                floor = base_cost
            if pos % interval and not jump:
                continue

            # A sudden increase can be a few costly recurring keys. Retain
            # recent answers so the next probe can benefit from them.
            trial = direct < 250 and not jump
            if not trial:
                first_index = pos - min(32 if jump else 128, len(block))
                price = _remember(memo, items, out, key, first_index, pos, direct)
                if price:
                    floor = max(floor, price)
                    continue
            reuse, hot = True, False
            hot_time = 0
            width, credit = (16, 0) if trial else (32, 160)
            last_rate = direct

        end = min(n, pos + width)
        block = items[pos:end]
        before = len(memo)
        t = _clock()
        if hot:
            # Only lookups happen inside this try. A miss leaves the matched
            # prefix in out. Start the ordinary loop at the first missing key.
            try:
                out.extend(map(lookup, block if key is None else map(key, block)))
            except KeyError:
                pos = len(out)
                width = 8
                end = min(end, pos + width)
                block = items[pos:end]
                t = _clock()
            else:
                if len(out) != end:
                    raise RuntimeError("projection raised StopIteration")
                block = ()
        for x in block:
            k = x if key is None else key(x)
            value = get(k, absent)
            if value is absent:
                value = memo[k] = fn(x)
            append(value)
        size = end - pos
        rate = (_clock() - t) / size
        misses = len(memo) - before
        # Within this loop only a real fn call inserts a new dictionary key.
        calls += misses
        pos = end
        if pos == n:
            break

        # A successful small trial can reveal a cycle spanning direct blocks.
        if trial and misses < .8 * size and rate < 1.5 * direct + 30:
            stop = pos - size
            if stop <= n // 2 and (stop <= 512 or direct > 105):
                _remember(memo, items, out, key, max(0, stop - 1024), stop, direct)

        # Distinguish a new callback cost from a new key cost. Calibration
        # consumes fresh positions, never rerunning fn on a completed item.
        jump = rate > 1.75 * direct + 90 or (hot and rate > 3 * last_rate + 120)
        cold = pos - size == 1 and (
            (misses == size and rate < .75 * direct)
            or (misses <= 1 and rate > max(80, .04 * direct) and n > 128)
        )
        # Even equal keys can become costly to compare. Recheck after
        # slow hits have paid for several direct samples.
        hot_time = hot_time + rate * size if not misses and rate > 80 else 0
        if (jump or cold or hot_time > 24 * direct) and n - pos >= 4:
            hot_time = 0
            probe = items[pos:pos + 4]
            t = _clock()
            values = [fn(x) for x in probe]
            direct = (_clock() - t) / 4
            out.extend(values)
            calls += 4
            pos += 4
            if direct >= .75 * rate:
                memo.update(zip(probe if key is None else map(key, probe), values))

        # After a fast block with hits, allow some misses while the measured
        # time stays below direct execution. Costly repeats can be sparse.
        if hot and not misses and rate <= direct and not jump:
            last_rate = rate
            width = min(16 if rate > 80 else hot_limit, width * 2)
            continue
        was_hot = hot
        hot = misses == 0
        last_rate = rate
        if misses < size and rate < direct * 1.05:
            credit = min(1536, int(size * direct / max(rate, 1)))
            interval = 128
        elif credit > 0 and rate < direct:
            credit -= size
        else:
            cheap_overhead = direct >= 260 and min(.4 * direct, 160) <= rate <= 1.3 * direct
            warming = (not was_hot and width <= 64 and misses < .75 * size
                       and rate < 1.8 * direct + 30)
            if not (cheap_overhead or warming):
                reuse = False
                interval = min(1024 if misses == size else 512, interval * 2)
                if not misses:
                    floor = max(floor, rate)
                elif rate > 3 * direct + 250:
                    floor = max(floor, .6 * rate)
                continue
        limit = 64
        if hot:
            limit = 16 if rate > 80 else hot_limit
        width = min(limit, width * 2)
    return out, calls
