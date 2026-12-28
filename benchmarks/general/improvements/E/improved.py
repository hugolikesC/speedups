"""Cancel locally and share a sparse prefix only for costly residuals."""

from itertools import accumulate
from math import isqrt
from operator import mul


# Bounds on local work per residual. These affect cost only.
_SAMPLES = 32
_EDGES = 6
_PARAGRAPHS = 6
_CHARS = 2048
_LOCAL_PAIRS = 64
_TILE_BITS = 8


def _groups(index, span_count, longest):
    """Collect components in arbitrary order and sort only within tiles."""
    n = len(index)
    if n <= 128 or n * n.bit_length() <= span_count + longest:
        # A small sort, or one already paid for by the input or output work.
        yield sorted(index)
        return

    buckets, pending = {}, {}
    for x, end in index.items():
        tile = x >> _TILE_BITS
        buckets.setdefault(tile, []).append(x)
        if end > x:
            # Include the tile of the right endpoint, even on a tile seam.
            stop = (end >> _TILE_BITS) + 1
            if stop > pending.get(tile, 0):
                pending[tile] = stop

    # Completed runs are disjoint. Every remaining start is outside them.
    # Thus any completed run we encounter must be entered at its first tile.
    closed = {}
    while pending:
        first, stop = pending.popitem()
        tile = first + 1
        while tile < stop:
            jump = closed.pop(tile, None)
            if jump is not None:
                tile = jump
            else:
                more = pending.pop(tile, 0)
                if more > stop:
                    stop = more
                tile += 1
        closed[first] = tile
    for first, stop in closed.items():
        cuts = []
        for tile in range(first, stop):
            if tile in buckets:
                cuts.extend(sorted(buckets[tile]))
        yield cuts


def _finish(data, answers, spans, measure):
    """Index a union by farthest reach at each distinct boundary."""
    if not spans:
        return tuple(answers)
    if len(spans) == 1:
        a, b, w, q = spans[0]
        answers[q] += w * measure(data, a, b)
        return tuple(answers)

    index, longest = {}, 0
    for a, b, _, _ in spans:
        if index.get(a, 0) < b:
            index[a] = b
            if b - a > longest:
                longest = b - a
        index.setdefault(b, b)

    for cuts in _groups(index, len(spans), longest):
        right = previous = total = 0
        for x in cuts:
            if x > right:
                total = 0
            elif previous < x:
                total += measure(data, previous, x)
            if index[x] > right:
                right = index[x]
            index[x] = total
            previous = x
    for a, b, w, q in spans:
        answers[q] += w * (index[b] - index[a])
    return tuple(answers)


def _squares(samples, a, b):
    block = samples[a:b]
    return sum(map(mul, block, block))


def _dense(samples, requests):
    """Use a dense table only with a certificate of demand and coverage."""
    lo, hi = len(samples), 0
    high = covered = demand = terms = 0
    for start, width, step, taps in requests:
        if not isinstance(taps, (list, tuple, range)):
            return None
        if not width or not taps:
            continue
        spread = step * (len(taps) - 1)
        if spread >= width or not sum(taps):
            return None
        # Every tap contains [start + spread, start + width).
        # Count only the part beyond all earlier cores.
        end = start + width
        if end > high:
            covered += end - max(high, start + spread)
            high = end
        if start < lo:
            lo = start
        if end + spread > hi:
            hi = end + spread
        demand += width - spread
        terms += len(taps)

    size = hi - lo
    if (size <= 0 or demand <= size or 2 * covered < size
            or size > _SAMPLES * terms):
        return None
    block = samples[lo:hi]
    prefix = list(accumulate(map(mul, block, block), initial=0))
    answers = []
    for start, width, step, taps in requests:
        start -= lo
        value = 0
        if width:
            for w in taps:
                if w:
                    value += w * (prefix[start + width] - prefix[start])
                start += step
        answers.append(value)
    return tuple(answers)


def _bands(a, width, step, taps):
    """Merge the two arithmetic progressions of weighted boundaries."""
    if not step:
        total = sum(taps)
        if total:
            yield a, a + width, total
        return
    if step >= width:
        for w in taps:
            if w:
                yield a, a + width, w
            a += step
        return

    count = len(taps)
    i = j = active = 0
    last, b = a, a + width
    while j < count:
        if i == count or b < a:
            x, delta = b, -taps[j]
            b += step
            j += 1
        elif a < b:
            x, delta = a, taps[i]
            a += step
            i += 1
        else:
            x, delta = a, taps[i] - taps[j]
            a += step
            b += step
            i += 1
            j += 1
        if delta:
            if active:
                yield last, x, active
            active += delta
            last = x


def _signal(samples, requests):
    if not isinstance(requests, (list, tuple)):
        requests = tuple(requests)
    dense = _dense(samples, requests)
    if dense is not None:
        return dense

    spans, answers = [], []
    for q, (start, width, step, taps) in enumerate(requests):
        if not isinstance(taps, (list, tuple, range)):
            taps = tuple(taps)
        value = 0
        if not width or not taps:
            answers.append(0)
            continue
        if step * (len(taps) - 1) <= width and not sum(taps):
            # The two frontiers are disjoint. Combine both at each change.
            if step:
                previous = start
                active = 0
                for w in taps:
                    if w:
                        if active:
                            size = start - previous
                            if size == 1:
                                left = samples[previous]
                                right = samples[previous + width]
                                value += active * (left * left - right * right)
                            elif size <= _SAMPLES:
                                left = samples[previous:start]
                                right = samples[previous + width:start + width]
                                value += active * (sum(map(mul, left, left))
                                                   - sum(map(mul, right, right)))
                            else:
                                spans.append((previous, start, active, q))
                                spans.append((previous + width, start + width, -active, q))
                        active += w
                        previous = start
                    start += step
        else:
            for a, b, w in _bands(start, width, step, taps):
                if b - a <= _SAMPLES:
                    value += w * _squares(samples, a, b)
                else:
                    spans.append((a, b, w, q))
        answers.append(value)
    return _finish(samples, answers, spans, _squares)


def _html(text, count):
    return (len(text) + 8 * count + 4 * text.count("&")
            + 3 * (text.count("<") + text.count(">"))
            + 5 * (text.count("'") + text.count('"')))


def _markup(data, a, b):
    return _html("".join(data[a:b]), b - a)


def _coalesce(pos, neg, q, spans):
    """Avoid expanding high multiplicities in large layouts."""
    events = {}
    for x in pos:
        events[x] = events.get(x, 0) + 1
    for x in neg:
        events[x] = events.get(x, 0) - 1
    active = last = 0
    for x in sorted(x for x, w in events.items() if w):
        if active:
            spans.append((last, x, active, q))
        active += events[x]
        last = x


def _book(data, requests):
    spans, answers = [], []
    for q, (old, new) in enumerate(requests):
        pos, neg = [], []
        for a, b in old:
            neg.append(a)
            pos.append(b)
        for a, b in new:
            pos.append(a)
            neg.append(b)
        if len(pos) > _LOCAL_PAIRS:
            _coalesce(pos, neg, q, spans)
            answers.append(0)
            continue
        pos.sort()
        neg.sort()
        plus, minus = [], []
        for a, b in zip(pos, neg):
            if a < b:
                group, w = plus, 1
            elif b < a:
                a, b, group, w = b, a, minus, -1
            else:
                continue
            if b - a > _PARAGRAPHS:
                spans.append((a, b, w, q))
                continue
            for i in range(a, b):
                text = data[i]
                if len(text) > _CHARS:
                    spans.append((i, i + 1, w, q))
                else:
                    group.append(text)
        value = _html("".join(plus), len(plus)) if plus else 0
        if minus:
            value -= _html("".join(minus), len(minus))
        answers.append(value)
    return _finish(data, answers, spans, _markup)


def _distance(points, a, b):
    x, y = points[a]
    total = 0
    for i in range(a + 1, b + 1):
        u, v = points[i]
        dx, dy = u - x, v - y
        total += isqrt(dx * dx + dy * dy)
        x, y = u, v
    return total


def _legs(points, path, pos, neg):
    cost = 0
    last = None
    for a, b in path:
        if last is not None and a != last:
            if last + 1 == a:
                pos.append(last)
                neg.append(a)
            elif a + 1 == last:
                pos.append(a)
                neg.append(last)
            else:
                x, y = points[last]
                u, v = points[a]
                dx, dy = x - u, y - v
                cost += isqrt(dx * dx + dy * dy)
        if a < b:
            pos.append(a)
            neg.append(b)
        elif b < a:
            pos.append(b)
            neg.append(a)
        last = b
    return cost


def _trail(points, requests):
    spans, answers = [], []
    for q, (old, new) in enumerate(requests):
        pos, neg = [], []
        value = _legs(points, new, pos, neg) - _legs(points, old, neg, pos)
        if len(pos) > _LOCAL_PAIRS:
            _coalesce(pos, neg, q, spans)
            answers.append(value)
            continue
        pos.sort()
        neg.sort()
        for a, b in zip(pos, neg):
            if a < b:
                w = 1
            elif b < a:
                a, b, w = b, a, -1
            else:
                continue
            if b - a > _EDGES:
                spans.append((a, b, w, q))
            elif b - a == 1:
                x, y = points[a]
                u, v = points[b]
                dx, dy = u - x, v - y
                value += w * isqrt(dx * dx + dy * dy)
            else:
                x, y = points[a]
                length = 0
                for i in range(a + 1, b + 1):
                    u, v = points[i]
                    dx, dy = u - x, v - y
                    length += isqrt(dx * dx + dy * dy)
                    x, y = u, v
                value += w * length
        answers.append(value)
    return _finish(points, answers, spans, _distance)


def improved(payload):
    """Return the entire ordered batch. No data survives the call."""
    kind, data, requests = payload
    if kind == "signal":
        return _signal(data, requests)
    if kind == "book":
        return _book(data, requests)
    if kind == "trail":
        return _trail(data, requests)
    raise ValueError("unknown application")
