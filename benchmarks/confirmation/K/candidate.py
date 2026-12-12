"""Choose direct evaluation, exact block copies or a batch-local dictionary."""
from itertools import islice
from operator import itemgetter
from sys import version_info
from time import perf_counter_ns as clock


class _Memo(dict):
    __slots__ = ("fn",)

    def __missing__(self, item):
        self[item] = answer = self.fn(item)
        return answer


def _finish(fn, items, out, calls):
    """Evaluate the untreated suffix after a nonempty prefix."""
    i = len(out)
    if i == len(items):
        return out, calls
    rows = iter(items)
    next(islice(rows, i - 1, i))
    if version_info < (3, 12):  # Before inlined comprehensions.
        tail = list(map(fn, rows))
        if len(tail) + i != len(items):
            raise RuntimeError("callback raised StopIteration")
    else:
        tail = [fn(x) for x in rows]
    tail[:0] = out
    return tail, calls + len(items) - i


def _same(a, b):
    # Speculation can compare keys that a dictionary keeps in separate
    # hash buckets. Incomparable keys give no evidence for a shortcut.
    try:
        return a == b
    except Exception:
        return False


def _lag(items, i, limit):
    # Include the anchor itself so .index never needs repr on a miss.
    try:
        a = items.index(items[i], max(0, i - limit), i + 1)
        if a < i:
            b = items.index(items[i], a + 1, i + 1)
            if items[a:a+8] == items[b:b+8]:
                return a, b - a
    except Exception:
        pass
    return 0, 0


def _copy(items, out, lag):
    """Every copied position must equal the one a lag earlier."""
    i, n = len(out), len(items)
    cycle = out[-lag:]
    copies = max(1, 32 // lag)
    while i < n:
        end = min(n, i + lag * copies)
        if not _same(items[i-lag:end-lag], items[i:end]):
            break
        values = cycle * copies
        out.extend(values if len(values) == end - i else values[:end-i])
        i = end
        if lag * copies < 2048:
            copies *= 4


def _light(fn, items, key, out, calls):
    """Look beyond a cheap or novel prefix before giving up on reuse."""
    if key is None and len(items) >= 128:
        limit = min(len(items) // 4, 1536)
        first = items[0]
        if type(first) is str or type(first) is bytes:
            limit = min(limit, max(16, 2048 // (1 + len(first))))
        a, lag = _lag(items, min(len(items) // 4, 2 * limit), limit)
        if lag:
            start = 0 if _same(items[:8], items[lag:lag+8]) else a
            i = len(out)
            out.extend([fn(x) for x in items[i:start+lag]])
            calls += len(out) - i
            _copy(items, out, lag)
    return _finish(fn, items, out, calls)


def _difference(x, y):
    """Locate a distinguishing window with total slicing linear in length."""
    a, b = 0, len(x)
    while b - a > 16:
        m = (a + b) // 2
        if x[a:m] == y[a:m]:
            a = m
        else:
            b = m
    return a


def _wide(fn, items, out):
    """Index long text or bytes by fragments. Recheck each hit in full."""
    cls = type(items[0])
    if type(items[1]) is cls and items[0] == items[1] and _same([items[0]] * len(items), items):
        return [out[0]] * len(items), len(out)
    table = {}
    shift = 0
    paid = calls = len(out)
    t = clock()
    for i, x in enumerate(items):
        if type(x) is not cls:
            return _finish(fn, items, out, calls)
        tag = len(x), x[shift:shift+16]
        if i < paid:
            table[tag] = x, out[i]
            continue
        if i == paid + 16 and calls == i and clock() - t < 16 * 660:
            return _finish(fn, items, out, calls)
        hit = table.get(tag)
        if hit is not None and hit[0] == x:
            out.append(hit[1])
            continue
        if hit is not None and not shift:
            # A common header hid a difference. Move the window once.
            shift = _difference(x, hit[0])
            table = {(len(a), a[shift:shift+16]): (a, v) for a, v in table.values()}
            tag = len(x), x[shift:shift+16]
        value = fn(x)
        calls += 1
        table[tag] = x, value
        out.append(value)
    return out, calls


def _cycle(fn, items, key, out, memo):
    """Test halved periods for a projected schedule of distinct jobs."""
    p = len(items) // 2
    first = [next(iter(memo))]
    if not _same(first, [key(items[p])]):
        return None
    if not _same([key(items[p-1])], [key(items[2*p-1])]):
        return None
    while p % 2 == 0 and p // 2 >= max(16, len(out)) and _same(first, [key(items[p//2])]):
        p //= 2
    if p > 1024:
        return None
    # Entry requires an entirely distinct paid prefix. Its keys are in order.
    head = list(memo) + [key(x) for x in items[len(out):p]]
    if len(set(map(hash, head[:8]))) < 4 or len(set(head)) != p:
        return None
    for i in range(p, len(items), p):
        if not _same(head[:len(items)-i], [key(x) for x in items[i:i+p]]):
            return None
    out.extend([fn(x) for x in items[len(out):p]])
    copies, tail = divmod(len(items), p)
    return out * copies + out[:tail], p


def _windows(items, i):
    n = len(items)
    if n - i < 64:
        rows = items[i:]
    else:
        rows = []
        for k in (1, 3, 5, 7):
            start = i + (n - i) * k // 8
            rows.extend(items[start:start+12])
    return rows


def _distant(items, key, i, memo):
    """Check later windows for local repeats or matches to past keys."""
    rows = _windows(items, i)
    keys = rows if key is None else [key(x) for x in rows]
    fresh = sum(k not in memo for k in set(keys))
    return fresh * 8 < len(keys) * 7


def run(fn, items, key=None):
    """Return ordered answers and actual calls on the original items.

    The operation is pure. Stable dictionary keys imply interchangeable,
    shareable answers. All decisions and stored values are local to this call.
    """
    n = len(items)
    if n < 8:
        return [fn(x) for x in items], n
    rows = iter(items)
    first = next(rows)
    t = clock()
    answer = fn(first)
    cost = clock() - t
    if first is items[1] is items[-1]:
        same = _same([first] * n, items) if key is None else all(x is first for x in items)
        if same:
            return [answer] * n, 1
    if n < 128 and cost < 720:
        tail = [fn(x) for x in rows]
        tail.insert(0, answer)
        return tail, n

    out = [answer]
    if cost < 600:
        head = items[1:17]
        t = clock()
        sample = [fn(x) for x in head]
        cost = (clock() - t) // 16
        out.extend(sample)
        if cost < (95 if key is None else 150):
            return _light(fn, items, key, out, len(out))

    if key is None:
        cls = type(first)
        if (cls is str or cls is bytes) and any(
                type(x) is cls and len(x) >= 512
                for x in (first, items[1], items[3], items[n//3], items[-1])):
            # Reused string objects can already have a cached hash.
            sample = items[:16] + items[max(16, n - 16):]
            if len(set(map(id, sample))) == len(sample):
                if cost < 550:
                    return _light(fn, items, key, out, len(out))
                return _wide(fn, items, out)
        memo = _Memo()
        memo.fn = fn
    else:
        memo = {}

    p = len(out)
    t = clock()
    if p == 1:
        memo[first if key is None else key(first)] = answer
    else:
        head = items[:p]
        memo.update(zip(head if key is None else [key(x) for x in head], out))
    seed = clock() - t
    if p == 1 and cost // 2 + 100 < seed <= 2 * cost + 600:
        # Confirm a costly projection or hash on a few fresh rows.
        probe = items[1:9]
        t = clock()
        dict.fromkeys(probe if key is None else [key(x) for x in probe])
        costly = clock() - t > len(probe) * cost * 2 // 3
    else:
        costly = seed > (2 * cost + 600 if p == 1 else p * cost * 3 // 4)
    if costly:
        sample = _windows(items, 0)
        if len(set(map(id, sample))) * 8 > len(sample) * 7:
            return _light(fn, items, key, out, p)
        # The list keeps every object alive. Identity implies the same
        # stable projection, even for unhashable records.
        key = id
        memo = dict(zip(map(id, items), out))

    # Each future miss adds one key. Earlier repeats are already paid for.
    extra = p - len(memo)
    if key is not None and n >= 128 and not extra and cost < 1800:
        matched = _cycle(fn, items, key, out, memo)
        if matched is not None:
            return matched

    width = 16
    while len(out) < n:
        i = len(out)
        block = items[i:i+width]
        before = len(memo)
        t = clock()
        if key is not None:
            out.extend([memo[k] if (k := key(x)) in memo else memo.setdefault(k, fn(x))
                        for x in block])
        elif len(block) == 1:
            out.append(memo[block[0]])
        else:
            out.extend(itemgetter(*block)(memo))
        if len(out) + 16 < n:
            rate = (clock() - t) // len(block)
            fresh = len(memo) - before
            if rate > 4 * cost + 800:
                return _finish(fn, items, out, len(memo) + extra)
            if width == 16:
                if len(memo) >= 8 and len(set(map(hash, islice(reversed(memo), 8)))) < 4:
                    return _light(fn, items, key, out, len(memo) + extra)
                width = 96
                continue
            if key is None and items[len(out)] in memo:
                _, lag = _lag(items, len(out), 1024)
                if lag:
                    _copy(items, out, lag)
            if rate < 700 and fresh * 8 >= len(block) * 7 and len(out) + 16 < n:
                if not _distant(items, key, len(out), memo):
                    return _light(fn, items, key, out, len(memo) + extra)
        width = 512
    return out, len(memo) + extra
