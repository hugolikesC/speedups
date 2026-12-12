"""Selective reuse for a fresh, ordered list of pure operations."""
from math import isqrt
from time import perf_counter_ns as _clock


_LIMIT = 32_768
_WINDOW = 4_096
_PIECE = 128
_PROBE = 16


class _Index(dict):
    """A local dictionary. The identity-key path can map its lookup directly."""

    __slots__ = ("fn",)

    def __missing__(self, item):
        self[item] = answer = self.fn(item)
        return answer


def _clustered(index):
    # Hash equality can discourage reuse. It can never establish a hit.
    recent = reversed(index)
    return len({hash(next(recent)) for _ in range(8)}) <= 2


def _direct(fn, items, out, end):
    """Evaluate an untouched span and estimate nanoseconds per direct call."""
    block = items[len(out):end]
    start = _clock()
    out += [fn(x) for x in block]
    return (_clock() - start) // len(block)


def _finish(fn, items, out, calls):
    start = len(out)
    for i in range(start, len(items), _WINDOW):
        out += [fn(x) for x in items[i:i + _WINDOW]]
    return out, calls + len(items) - start


def _window(index, key, items, out, end, dense, cost):
    """Consume a window. Return actual misses and whether to switch to direct."""
    fn, get, put = index.fn, index.get, index.setdefault
    initial = len(index)
    for i in range(len(out), end, _PIECE):
        before = len(index)
        block = items[i:min(end, i + _PIECE)]
        started = _clock()
        # The private mutable index is a distinct sentinel, even for cached None.
        if key is not None:
            out += [v if (v := get((k := key(x)), index)) is not index
                    else put(k, fn(x)) for x in block]
        elif dense:
            out.extend(map(index.__getitem__, block))
            if len(out) != i + len(block):
                raise RuntimeError("callback raised StopIteration")
        else:
            out += [v if (v := get(x, index)) is not index
                    else put(x, fn(x)) for x in block]

        # Expensive projections or hashing can dominate even on hits.
        new = len(index) - before
        if new >= 8 and _clustered(index):
            return len(index) - initial, True
        if new * 2 < len(block) and _clock() - started > 2000 + len(block) * (2 * cost + 150):
            return len(index) - initial, True
    return len(index) - initial, False


def _remember(index, items, out, start, end):
    """Restore a recent interval of known answers without calling fn."""
    for i in range(start, end, _PIECE):
        stop = min(end, i + _PIECE)
        before = len(index)
        index.update(zip(items[i:stop], out[i:stop]))
        if len(index) - before >= 8 and _clustered(index):
            return False
    return True


def run(fn, items, key=None):
    """Return ordered immutable answers in a list and the real call count.

    Equal dictionary keys must imply interchangeable answers. A supplied
    projection must be total. This function retains no data between batches.
    """
    n = len(items)
    if n < 12:
        return [fn(x) for x in items], n
    start = _clock()
    first = fn(items[0])
    cost = _clock() - start
    out = [first]
    if n < _PIECE and cost < 180:
        return _finish(fn, items, out, 1)

    # These timing samples all contribute to the result. Keep checking for
    # a change in callback cost on long stretches of inexpensive work.
    if n >= _PIECE and cost < 1800 and items[0] is not items[1]:
        cost = _direct(fn, items, out, 24)
        if cost < (108 if key is None else 145):
            cost = _direct(fn, items, out, 64)
            span = (min(640, max(256, n // 12)) if key is None
                    else min(384, max(96, n // 40)))
            threshold = 60 if key is None else 80
            while cost < threshold:
                cost = _direct(fn, items, out, min(n, len(out) + span))
                if len(out) == n:
                    return out, n
                if cost >= threshold and n - len(out) > 16:
                    cost = _direct(fn, items, out, len(out) + 8)

    # Seed the table only from completed positions. Count every direct call
    # even if several of those positions have the same key.
    index = _Index()
    index.fn = fn
    pos = calls = len(out)
    head = min(_PROBE, pos)
    start = _clock()
    if head == 1:
        index[items[0] if key is None else key(items[0])] = first
    elif key is None:
        index.update(zip(items[pos - head:pos], out[-head:]))
    else:
        for i in range(pos - head, pos):
            index[key(items[i])] = out[i]
    lookup = max(68 if key is None else 90, (_clock() - start - 700) // head)
    if len(index) >= 8 and _clustered(index):
        return _finish(fn, items, out, calls)
    if lookup > cost * 3 // 2 + 75:
        while cost < lookup and pos < n:
            end = min(n, pos + 192)
            cost = _direct(fn, items, out, end)
            calls += end - pos
            pos = end
        if pos == n:
            return out, calls

    # A square-root sample can reveal scattered duplicates. Spend more on
    # the pilot when individual evaluations appear relatively expensive.
    if key is None:
        lookup = min(lookup, 90)
    stride = min(1024, 1 << max(7, n.bit_length() - 5))
    width = min(2048, max(3 * isqrt(n), n * cost // (32 * lookup)))
    dense = n < _PIECE or len(index) * 3 < head
    end = min(n, pos + max(width, 512 if dense else 32))
    initial = last_full = pos
    probe = False
    phase = 0
    while True:
        start = _clock()
        misses, stop = _window(index, key, items, out, end, dense, cost)
        elapsed = _clock() - start
        calls += misses
        if len(out) == n or stop:
            break
        width = end - pos
        hits = width - misses
        if probe and misses:
            cost = max(cost, (elapsed - width * lookup) // misses)
        if elapsed > width * (cost * 4 + 500) and misses * 2 > width:
            break

        dense = misses * 3 < width
        price = (18 if key is None else 46) if dense else lookup
        if pos == initial:
            sample = width + head
            keep = (sample - len(index)) * cost >= price * (sample * sample // n + 1)
        elif probe:
            keep = hits >= 2 and hits * cost >= 4 * price
            # A returning sequence may repeat a whole earlier interval.
            if keep and key is None and hits * 2 >= width and end + 256 < n:
                lo = max(last_full, end - _WINDOW)
                if not _remember(index, items, out, lo, pos):
                    break
        else:
            # Allow a lower hit rate early while the table fills.
            keep = hits * cost * min(n, 4 * end) >= price * width * end
        if not probe or keep:
            last_full = end
        if len(index) >= _LIMIT:
            index.clear()
        pos = end
        if keep:
            end = min(n, pos + min(_WINDOW, max(768, pos)))
            probe = False
        else:
            # Stagger probes to avoid always inspecting the same part of a cycle.
            step = (pos // stride + 1) * stride + (phase * 29 % (stride // 2))
            phase += 1
            if n - step < 24 or n < 384:
                break
            cost = _direct(fn, items, out, step)
            calls += step - pos
            pos, end = step, step + _PROBE
            probe = True
            dense = False
    return _finish(fn, items, out, calls)
