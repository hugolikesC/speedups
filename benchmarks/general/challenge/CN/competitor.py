"""Per-job memoization by the resolved arguments of each preview."""

from bisect import bisect_right
from functools import cache
from heapq import heapreplace
from itertools import accumulate


def _line_renderer(words):
    n = len(words)
    positive = n and min(words) > 0
    if positive:
        ends = [total + i for i, total in enumerate(accumulate(words, initial=0))]

    @cache
    def lines(width, indent):
        cuts = []
        if positive and indent >= 0:
            # The first word also faces the preview's one-space admission test.
            pos = bisect_right(ends, width + 1) - 1 if width > words[0] else 0
            room = width + 1 - indent
            while pos < n:
                cuts.append(pos)
                # A continuation always accepts the word that caused a break.
                pos = bisect_right(ends, ends[pos] + room, pos + 2) - 1
        else:
            # A zero length may keep the no-leading-space rule active.
            busy = 0
            for i, word in enumerate(words):
                if busy + word >= width:
                    cuts.append(i)
                    busy = word + indent
                else:
                    busy += word + bool(busy)
        cuts.append(n)
        return tuple(cuts)

    return lines


def _crew_renderer(jobs):
    @cache
    def dispatch(count, extra):
        free = [(0, i) for i in range(count)]
        if extra is not None:
            free.append((extra, count))
        assignments = []
        for arrival, duration in jobs:
            when, slot = free[0]
            finish = (arrival if arrival > when else when) + duration
            heapreplace(free, (finish, slot))
            assignments.append((slot, finish))
        return tuple(assignments)

    return dispatch


def _curve(levels):
    # Bin j ends at floor((255*j + 127) / levels), inclusive.
    if levels >= 255:
        return bytes(range(256))
    pieces = []
    begin = 0
    for j in range(levels):
        stop = (255 * j + 127) // levels + 1
        sample = (255 * j + levels // 2) // levels
        pieces.append(bytes((sample,)) * (stop - begin))
        begin = stop
    pieces.append(b'\xff' * (256 - begin))
    return b''.join(pieces)


def _gray_renderer(pixels):
    curve = cache(_curve)

    @cache
    def render(levels, offset, feedback):
        table = curve(levels)
        if not feedback:
            if offset > 0:
                table = table[offset:] + b'\xff' * min(offset, 256)
            elif offset < 0:
                table = b'\0' * min(-offset, 256) + table[:offset]
            return pixels.translate(table)
        bias = offset
        strip = bytearray()
        for pixel in pixels:
            x = pixel + bias
            value = 0 if x < 0 else 255 if x > 255 else table[x]
            strip.append(value)
            bias = offset + ((x - value) * feedback >> 3)
        return bytes(strip)

    return render


def competitor(payload):
    kind, data, initial, edits = payload
    state = list(initial)
    previews = []
    if kind == "lines":
        render = _line_renderer(data)
        for key, value in edits:
            state[key] = value
            style = state[4]
            previews.append(render(state[1 + state[0]], state[4 + style] if style else 0))
    elif kind == "servers":
        render = _crew_renderer(data)
        for key, value in edits:
            state[key] = value
            pool = state[0]
            count = state[pool + 1]
            start = state[pool + 5] if state[4] else None
            if start == 0:
                count += 1
                start = None
            previews.append(render(count, start))
    elif kind == "gray":
        render = _gray_renderer(bytes(data))
        for key, value in edits:
            state[key] = value
            previews.append(render(state[1 + state[0]], state[5] if state[4] else 0,
                                   state[7] if state[6] else 0))
    else:
        raise ValueError(kind)
    return tuple(previews), tuple(state)
