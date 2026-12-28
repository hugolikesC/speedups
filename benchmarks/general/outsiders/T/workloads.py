"""Preview safe centers for a circular print cut around several motifs."""

from bisect import bisect_left, bisect_right
from functools import reduce
from math import isqrt
from operator import and_
from random import Random


def label():
    return (
        "Preview circular sticker cuts while repositioning artwork",
        "Adjust individual print margins on a fine grid of nearby cuts",
    )


def _rule(x, y, extent):
    # A motif and its reserved border must fit inside a radius-120 cut.
    radius = 120 - extent
    return x, y, radius * radius


def _grid(step):
    return tuple((x * step, y * step) for y in range(-5, 6) for x in range(-8, 9))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    # Move one motif at a time. Each drag reports intermediate positions.
    positions = [(-59, -31), (59, -28), (-45, 42), (48, 40), (0, 0)]
    art = [(x + pick(11) - 5, y + pick(11) - 5, 14 + pick(11))
           for x, y in positions]
    initial = tuple(_rule(*item) for item in art)
    edits = []
    for _ in range(9):
        k = pick(len(art))
        x, y, extent = art[k]
        dx, dy = pick(25) - 12, pick(25) - 12
        steps = 1 + pick(4)
        for t in range(1, steps + 1):
            art[k] = x + dx * t // steps, y + dy * t // steps, extent
            edits.append((k, _rule(*art[k])))
    ordinary = ('delivery', _grid(9 + pick(3)), initial, tuple(edits))

    # On a nearly centered design, proof each border separately in turn.
    corners = ((-68, -35), (68, -35), (68, 35), (-68, 35))
    centers = tuple((x + pick(7) - 3, y + pick(7) - 3) for x, y in corners)
    extents = tuple(15 + pick(5) for _ in centers)
    initial = tuple(_rule(x, y, e) for (x, y), e in zip(centers, extents))
    edits = []
    for _ in range(6):
        for k, (x, y) in enumerate(centers):
            edits.append((k, _rule(x, y, extents[k] + pick(10))))
    adverse = ('delivery', _grid(3), initial, tuple(edits))
    return {'ordinary': ordinary, 'adverse': adverse}


def _disk(rule, lines, prefix):
    a, b, squared = rule
    mask = 0
    for y, shift, xs in lines:
        dy = y - b
        remaining = squared - dy * dy
        if remaining >= 0:
            reach = isqrt(remaining)
            left = bisect_left(xs, a - reach)
            right = bisect_right(xs, a + reach)
            mask |= (prefix[right] ^ prefix[left]) << shift
    return mask


def special(payload):
    """Intersect exact scanline spans without rearranging candidate centers."""
    kind, rows, initial, edits = payload
    if kind != 'delivery':
        raise ValueError('expected point and disk constraints')
    n = len(rows)
    if not initial:
        return (b'\x01' * n,)

    lines = []
    for i, (x, y) in enumerate(rows):
        if i == 0 or y != last_y or x < xs[-1]:
            xs = []
            lines.append((y, 8 * i, xs))
        xs.append(x)
        last_y = y

    # Entry j has a low bit set in each of the first j bytes.
    prefix = [0]
    for _ in range(max((len(xs) for _, _, xs in lines), default=0)):
        prefix.append((prefix[-1] << 8) | 1)

    masks = [_disk(rule, lines, prefix) for rule in initial]
    frames = [reduce(and_, masks).to_bytes(n, 'little')]
    for k, rule in edits:
        masks[k] = _disk(rule, lines, prefix)
        frames.append(reduce(and_, masks).to_bytes(n, 'little'))
    return tuple(frames)
