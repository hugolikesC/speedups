"""Share preview decisions over integer ranges within a single batch."""

from bisect import bisect_right
from functools import cache
from heapq import heapify, heappush, heapreplace
from itertools import chain
from math import gcd
from operator import itemgetter


def _wrap(words, width, indent):
    # Zero-length words can suppress a space even after the first test.
    ends = []
    used = 0
    for i, size in enumerate(words):
        if used + size >= width:
            ends.append(i)
            used = indent + size
        else:
            used += size + (used != 0)
    ends.append(len(words))
    return tuple(ends)


def _reflow(words):
    n = len(words)
    whole = (n,)
    if not words:
        return lambda width, indent: whole
    if min(words) <= 0:
        @cache
        def scan(width, indent):
            return _wrap(words, width, indent)
        return scan

    # P[i] measures the first i words, charging a space for every word.
    prefix = [0]
    for size in words:
        prefix.append(prefix[-1] + 1 + size)
    # Try a coarser exact unit before falling back to predecessor search.
    unit = gcd(*prefix) if prefix[-1] > 16 * n else 1
    if unit > 1:
        prefix = [p // unit for p in prefix]
    span = prefix[-1]
    longest = (max(words) + 1) // unit
    inverse = None
    if span <= 16 * n:
        # At every address store the rightmost prefix that fits. Extend
        # the last run so every positive room up to span is a safe stride.
        inverse = []
        for i in range(n):
            inverse.extend([i] * (prefix[i + 1] - prefix[i]))
        inverse.extend([n] * (span + 1))

    def layout(first, room):
        if first >= span:
            return whole
        cuts = []
        if inverse is None:
            pos = bisect_right(prefix, first) - 1
            while pos < n:
                cuts.append(pos)
                pos = bisect_right(prefix, prefix[pos] + room, pos + 2) - 1
        else:
            pos = inverse[first]
            if room >= longest:
                while pos < n:
                    cuts.append(pos)
                    pos = inverse[prefix[pos] + room]
            elif room <= 0:
                return tuple(range(pos, n + 1))
            else:
                while pos < n:
                    cuts.append(pos)
                    nxt = inverse[prefix[pos] + room]
                    # A break puts its triggering word on the next line.
                    pos = nxt if nxt > pos else pos + 1
        cuts.append(n)
        return tuple(cuts)

    if unit > 1:
        layout = cache(layout)

    @cache
    def lines(width, indent):
        if indent < 0:
            return _wrap(words, width, indent)
        # Even the first word faces a one-space admission test. Resolve
        # that predicate before rounding capacities down to whole units.
        first = width + 1 if width > words[0] else 0
        room = width + 1 - indent
        if unit > 1:
            return layout(first // unit, room // unit)
        return layout(first, room)

    return lines


def _tail(jobs, first, heap, plan):
    for i in range(first, len(jobs)):
        arrival, duration = jobs[i]
        ready, worker = heap[0]
        finish = (arrival if arrival > ready else ready) + duration
        heapreplace(heap, (finish, worker))
        plan.append((worker, finish))
    return tuple(plan)


def _variants(jobs, count, plans, initial, busy, ends):
    """Fork the regular plan only at the first use of an extra worker."""
    first = ends[count - 1]
    heap = busy[:count]
    heapify(heap)
    plan = initial[:first]
    if len(plans) == 1:
        start, box = next(iter(plans.items()))
        if start is not None:
            heappush(heap, (start, count))
        box[0] = _tail(jobs, first, heap, plan)
        return

    pending = sorted((s for s in plans if s is not None), reverse=True)
    for i in range(first, len(jobs)):
        ready, worker = heap[0]
        arrival, duration = jobs[i]
        # The extra worker loses equal-time ties to every regular worker.
        while pending and pending[-1] < ready:
            start = pending.pop()
            finish = (arrival if arrival > start else start) + duration
            branch = heap.copy()
            heappush(branch, (finish, count))
            prefix = plan.copy()
            prefix.append((count, finish))
            answer = _tail(jobs, i + 1, branch, prefix)
            plans[start][0] = answer
            # All starts already available at this arrival leave the
            # identical plan prefix and identical next heap.
            while pending and pending[-1] < ready and pending[-1] <= arrival:
                plans[pending.pop()][0] = answer
        if not pending:
            if None in plans:
                plans[None][0] = _tail(jobs, i, heap, plan)
            return
        finish = (arrival if arrival > ready else ready) + duration
        heapreplace(heap, (finish, worker))
        plan.append((worker, finish))

    # All remaining starts were too late to affect any decision.
    answer = tuple(plan)
    for box in plans.values():
        if box[0] is None:
            box[0] = answer


def _dispatch(jobs, state, edits):
    groups = {}

    @cache
    def request(count, start):
        box = [None]
        groups.setdefault(count, {})[start] = box
        return box

    slots = []
    for field, value in edits:
        state[field] = value
        pool = state[0]
        count = state[pool + 1]
        start = state[pool + 5] if state[4] else None
        if start == 0:
            count += 1
            start = None
        slots.append(request(count, start))

    # Until all workers become busy the smallest free ID advances only
    # on a positive finish. Stop once the largest requested pool is busy.
    largest = max(groups)
    initial = []
    busy = []
    ends = []
    for i, (arrival, duration) in enumerate(jobs):
        worker = len(busy)
        finish = arrival + duration
        initial.append((worker, finish))
        if finish:
            busy.append((finish, worker))
            ends.append(i + 1)
            if len(busy) == largest:
                break

    limit = largest + 1
    if len(initial) == len(jobs):
        limit = initial[-1][0] + 1 if initial else 0
        unlimited = tuple(initial)
    for count, plans in groups.items():
        if count >= limit:
            for box in plans.values():
                box[0] = unlimited
        else:
            _variants(jobs, count, plans, initial, busy, ends)
    return tuple(map(itemgetter(0), slots))


def _padded_curve(levels):
    # The two extra blocks represent [256, 511] and [-256, -1].
    if levels >= 255:
        raw = bytes(range(256))
    else:
        pieces = []
        lo = 0
        for i in range(levels):
            hi = (255 * i + 127) // levels + 1
            value = (255 * i + levels // 2) // levels
            pieces.append(bytes((value,)) * (hi - lo))
            lo = hi
        pieces.append(b"\xff" * (256 - lo))
        raw = b"".join(pieces)
    return raw + b"\xff" * 256 + b"\0" * 256


def _tones(pixels):
    curve = cache(_padded_curve)

    @cache
    def solid(value):
        return bytes((value,)) * len(pixels)

    @cache
    def render(levels, offset, feedback):
        if levels >= 255 and not offset:
            return pixels
        if feedback >= 0:
            if offset <= -255:
                return solid(0)
            if offset >= 255:
                return solid(255)
        table = curve(levels)
        if not feedback:
            if offset < 0:
                return pixels.translate(table[offset:] + table[:256 + offset])
            return pixels.translate(table[offset:offset + 256])

        bias = offset
        result = bytearray()
        # Invariant: |bias| <= 256. In the clipped tails the distance
        # between an adjusted sample and its output is at most |bias|.
        if abs(offset) + 32 * abs(feedback) <= 256:
            if len(pixels) >= 4 * len(table):
                # Compile both the output and next state of each transition.
                domain = chain(range(512), range(-256, 0))
                step = [(v, offset + ((x - v) * feedback >> 3))
                        for x, v in zip(domain, table)]
                for pixel in pixels:
                    value, bias = step[pixel + bias]
                    result.append(value)
            else:
                for pixel in pixels:
                    x = pixel + bias
                    value = table[x]
                    result.append(value)
                    bias = offset + ((x - value) * feedback >> 3)
        else:
            for pixel in pixels:
                x = pixel + bias
                value = 0 if x < 0 else 255 if x > 255 else table[x]
                result.append(value)
                bias = offset + ((x - value) * feedback >> 3)
        return bytes(result)

    return render


def improved(payload):
    kind, data, initial, edits = payload
    state = list(initial)
    if not edits:
        return (), tuple(state)
    if kind == "servers":
        return _dispatch(data, state, edits), tuple(state)

    previews = []
    if kind == "lines":
        render = _reflow(data)
        for field, value in edits:
            state[field] = value
            style = state[4]
            previews.append(render(state[1 + state[0]], state[4 + style] if style else 0))
    elif kind == "gray":
        render = _tones(bytes(data))
        for field, value in edits:
            state[field] = value
            previews.append(render(state[1 + state[0]], state[5] if state[4] else 0,
                                   state[7] if state[6] else 0))
    else:
        raise ValueError(kind)
    return tuple(previews), tuple(state)
