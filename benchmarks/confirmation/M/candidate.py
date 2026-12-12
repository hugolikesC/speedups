"""Batch-local sharing with a guarded key index and bounded-width tags."""

from itertools import count, islice
from operator import itemgetter
from time import perf_counter_ns as clock


def _finish(fn, it, out, n):
    tail = [fn(x) for x in it]
    tail[:0] = out
    return tail, n


class _Text(dict):
    __slots__ = ("fn",)

    def __missing__(self, x):
        self[x] = value = self.fn(x)
        return value


def _pairs(rows, T=type, K=tuple, I=int):
    """Fast path for a sequence of integer pairs within each tuple."""
    try:
        for row in rows:
            if K is not T(row):
                return False
            for pair in row:
                if K is not T(pair):
                    return False
                a, b = pair
                if I is not T(a) or I is not T(b):
                    return False
    except ValueError:  # Unpacking an exact tuple of another width.
        return False
    return True


def _records(rows, T=type, K=tuple, I=int, S=str, B=bytes):
    """Only exact atoms, plus bounded nesting for integer records."""
    try:
        for row in rows:
            if K is not T(row):
                return False
            for field in row:
                t = T(field)
                if t is I or t is S or t is B:
                    continue
                if t is not K:
                    return False
                for x in field:
                    if I is T(x):
                        continue
                    if K is not T(x):
                        return False
                    a, b = x
                    if I is not T(a) or I is not T(b):
                        return False
    except ValueError:
        return False
    return True


def _alternative(overflow, tag, i, keys):
    """Keep a short list of other witnesses when a tag is ambiguous."""
    bucket = overflow.setdefault(tag, [])
    for j in bucket:
        if keys[j] == keys[i]:
            return j
    if len(bucket) < 8:
        bucket.append(i)
    return i


def _ragged(fn, items, keys, out, T=type, K=tuple, I=int):
    """For long integer records, check the body only on a repeated tag."""
    first, overflow = {}, {}
    head = keys[0][0]
    if head.bit_length() <= 60:
        first[head] = 0
    hits = 0
    for i in range(len(out), len(keys)):
        x = keys[i]
        if K is T(x) and len(x) > 3 and I is T(x[0]) and x[0].bit_length() <= 60:
            tag = x[0]
            j = first.setdefault(tag, i)
            if j != i:
                # A negative entry encodes a previously validated position.
                if j >= 0:
                    for v in keys[j]:
                        if I is not T(v):
                            first[tag] = i
                            break
                    else:
                        first[tag] = j = ~j
                if j < 0:
                    j = ~j
                    for v in x:
                        if I is not T(v):
                            break
                    else:
                        if x != keys[j]:
                            j = _alternative(overflow, tag, i, keys)
                        if j < i:
                            out.append(out[j])
                            hits += 1
                            continue
        out.append(fn(items[i]))
    return out, len(keys) - hits


def _tagged(fn, items, keys, out, kind):
    """An inexpensive tag proposes a witness. Check the complete key."""
    first, overflow = {}, {}
    hits = 0
    prefix = len(out)
    for i, x in enumerate(keys):
        if kind is tuple:
            tag = (x[0][0].bit_length(), x[0][1].bit_length()) if x else None
            if x and max(tag) < 64:
                tag = x[0]
        elif kind is int:
            tag = x.bit_length(), (x & 0xffffffff if x >= 0 else None)
        else:
            tag = x[:12] + x[-12:]
        j = first.setdefault(tag, i)
        if i < prefix:
            continue
        if j < i and keys[j] != x:
            j = _alternative(overflow, tag, i, keys)
        if j < i:
            out.append(out[j])
            hits += 1
        else:
            out.append(fn(items[i]))
    return out, len(keys) - hits


def _index(fn, items, keys, it, out, cost, text):
    """Hash each key once, then work in order of first occurrence."""
    n, prefix = len(items), len(out)
    first = {}
    stream = map(first.setdefault, keys, count())
    if text:
        indices = tuple(stream)
    else:
        # Probe the cost of hashing. Check again for late collision clusters.
        budget = max(500, cost)
        start = clock()
        indices = list(islice(stream, 8))
        if clock() - start > 8 * budget:
            return _finish(fn, it, out, n)
        for _ in range(8, n, 256):
            start = clock()
            indices.extend(islice(stream, 256))
            if clock() - start > 256 * budget:
                return _finish(fn, it, out, n)
    if len(first) == n:
        return _finish(fn, it, out, n)

    # Every duplicate in the direct prefix was a real call too.
    extra = prefix - len(set(indices[:prefix])) if prefix > 1 else 0
    out.extend([None] * (n - prefix))
    for i in islice(first.values(), prefix - extra, None):
        out[i] = fn(items[i])
    return list(itemgetter(*indices)(out)), len(first) + extra


def _reuse(fn, items, key, it, out, cost, T=type):
    n = len(items)
    if n > 4096:
        # A cheap batch finishes before this branch. Limit table memory
        # on longer jobs and make a new decision at each boundary.
        first = items[:4096]
        result, calls = _reuse(fn, first, key, islice(it, 4096 - len(out)), out, cost)
        for i in range(4096, n, 4096):
            part, used = run(fn, items[i:i + 4096], key)
            result.extend(part)
            calls += used
        return result, calls
    keys = items
    if key is not None:
        # The pure projection can be sampled at both ends.
        start = clock()
        head = [key(x) for x in items[:4]]
        tail = [key(x) for x in items[-4:]]
        if clock() - start > max(1800, 6 * cost):
            return _finish(fn, it, out, n)
        keys = [key(x) for x in items[4:-4]]
        keys[:0] = head
        keys.extend(tail)

    # Type identity avoids even custom metaclass hash and equality.
    kind = T(keys[0])
    text = kind is str or kind is bytes
    if text or kind is int:
        width = len if text else int.bit_length
        limit = 1024 if text else 4096
        wide = False
        for x in keys:
            if kind is not T(x):
                return _finish(fn, it, out, n)
            if width(x) > limit:
                wide = True
        if wide:
            return _tagged(fn, items, keys, out, kind)
    elif kind is tuple:
        head = keys[0]
        if head and T(head[0]) is tuple:
            if not _pairs(keys):
                return _finish(fn, it, out, n)
            if len(head) > 8:
                return _tagged(fn, items, keys, out, kind)
        elif len(head) > 8 and T(head[0]) is int:
            return _ragged(fn, items, keys, out)
        elif not _records(keys):
            return _finish(fn, it, out, n)
    else:
        return _finish(fn, it, out, n)

    # Share repeated halves, including duplicates within the first period.
    step = n
    while step % 2 == 0 and keys[0] == keys[step // 2]:
        if keys[:step // 2] != keys[step // 2:step]:
            break
        step //= 2
    if step < n:
        if step <= len(out):
            return out[:step] * (n // step), len(out)
        rest = islice(it, step - len(out))
        values, calls = _index(fn, items[:step], keys[:step], rest, out, cost, text)
        return values * (n // step), calls

    if text and key is None:
        memo = _Text()
        memo.fn = fn
        memo.update(zip(items, out))
        extra = len(out) - len(memo)
        # At least two lookups, so itemgetter returns an ordered tuple.
        out.extend(itemgetter(*items[len(out):])(memo))
        return out, len(memo) + extra
    return _index(fn, items, keys, it, out, cost, text)


def run(fn, items, key=None):
    """Return ordered answers and the number of real fn calls on this list."""
    if type(items) is not list:
        direct = [fn(x) for x in items]
        return direct, len(direct)
    n = len(items)
    if n < 32:
        return [fn(x) for x in items], n

    # Timing only chooses a schedule. A short second probe catches a cheap
    # first item followed by substantial work. Keep all completed answers.
    it = iter(items)
    x = next(it)
    start = clock()
    value = fn(x)
    cost = clock() - start
    if n < 80 and cost < 1000:
        tail = [fn(x) for x in it]
        tail.insert(0, value)
        return tail, n
    out = [value]
    if cost < 650:
        start = clock()
        sample = [fn(x) for x in islice(it, 12)]
        cost = (clock() - start) // 12
        out.extend(sample)
        if cost < (110 if key is None else 305) or (
                cost < 310 and (type(x) is bytes or type(x) is str) and len(x) > 128):
            return _finish(fn, it, out, n)
    return _reuse(fn, items, key, it, out, cost)
