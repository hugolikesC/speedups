"""Packet cost queries for a two-mode monochrome label printer."""

from functools import reduce
from itertools import accumulate
from random import Random


def label():
    return ("Compare packet heights for a monochrome print job",
            "Reprice small crops while retouching striped artwork")


def _line(runs):
    # Row-major costs for literal and run-length modes, including a switch.
    return (16, runs + 2, 18, runs)


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    height = 176 + pick(33)
    image = []
    while len(image) < height:
        # Margins, lettering and stippled artwork in successive bands.
        for low, high, length in ((1, 1, 3 + pick(6)), (5, 25, 12 + pick(11)),
                                  (30, 75, 7 + pick(14))):
            for _ in range(length):
                image.append(_line(low + pick(high - low + 1)))
    proofs = []
    for revision in range(4):
        if revision:
            first = pick(height - 2)
            for i in range(first, first + 3):
                proofs.append((1, i, _line(3 + pick(26))))
        for h in (16, 24, 32, 48, 64):
            for top in range(0, height, h):
                proofs.append((0, top, min(top + h, height)))
    ordinary = (2, tuple(image[:height]), tuple(proofs))

    # A striped design has about eight dark bands across each line.
    stripes = tuple(_line(14 + pick(5)) for _ in range(height))
    retouch = []
    for _ in range(96):
        i = pick(height)
        retouch.append((1, i, _line(14 + pick(5))))
        radius = 1 + pick(5)
        retouch.append((0, max(0, i - radius), min(height, i + radius + 1)))
    adverse = (2, stripes, tuple(retouch))
    return {"ordinary": ordinary, "adverse": adverse}


def _common(a, b):
    """Can every entry/exit pair take the same intermediate mode optimally?"""
    x, y = a[0] - a[1], a[2] - a[3]
    u, v = b[2] - b[0], b[3] - b[1]
    if x > y:
        x, y = y, x
    if u > v:
        u, v = v, u
    return y <= u or x >= v


def _join(left, right):
    a, b, c, d = left
    e, f, g, h = right
    return (min(a + e, b + g), min(a + f, b + h),
            min(c + e, d + g), min(c + f, d + h))


def _forward(data, delta, step, start):
    """Repair forward cost differences and increments in the mode-zero cost."""
    changed = False
    for i in range(start, len(data)):
        a, b, c, d = data[i]
        diff = delta[i]
        base = min(a, diff + c)
        if base != step[i]:
            step[i] = base
            changed = True
        value = min(b, diff + d) - base
        if delta[i + 1] == value:
            break
        delta[i + 1] = value
    return changed


def _backward(data, delta, start):
    for i in range(start, -1, -1):
        a, b, c, d = data[i]
        diff = delta[i + 1]
        value = min(c, d + diff) - min(a, b + diff)
        if delta[i] == value:
            break
        delta[i] = value


def special(payload):
    """Return the four min-plus costs in order for each job 2 query."""
    job, items, events = payload
    if job != 2:
        raise ValueError("Expected a two-mode cost stream")
    data = list(items)
    n = len(data)
    boundaries = 0
    for i in range(1, n):
        if _common(data[i - 1], data[i]):
            boundaries |= 1 << i

    forward = prefix = None
    results = []
    for edit, l, r in events:
        if edit:
            if data[l] == r:
                continue
            data[l] = r
            for k in (l, l + 1):
                if 0 < k < n:
                    if _common(data[k - 1], data[k]):
                        boundaries |= 1 << k
                    else:
                        boundaries &= ~(1 << k)
            if forward is not None:
                if _forward(data, forward, step, l):
                    prefix = None
                _backward(data, backward, l)
        elif l == r:
            results.append(None)
        elif not ((boundaries >> (l + 1)) & ((1 << (r - l - 1)) - 1)):
            results.append(reduce(_join, data[l:r]))
        else:
            if forward is None:
                forward = [0] + [None] * n
                backward = [None] * n + [0]
                step = [0] * n
                _forward(data, forward, step, 0)
                _backward(data, backward, n - 1)
            if prefix is None:
                prefix = list(accumulate(step, initial=0))
            # A common intermediate mode makes the two endpoint costs additive.
            start, end = backward[l], forward[r]
            base = prefix[r] - prefix[l] - min(0, forward[l] + start)
            results.append((base, base + end, base + start, base + start + end))
    return tuple(results)
