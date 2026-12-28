"""Cumulative staging load when one station serves two FIFO lanes."""

from random import Random


def label():
    return ("Merge two lanes of standard replenishment totes at one station",
            "Merge one-off orders with different tote contents in every wave")


def _remaining(loads):
    counts = [sum(loads)]
    for count in loads:
        counts.append(counts[-1] - count)
    return counts


def _grid(first, second, background):
    left = _remaining(first)
    right = _remaining(second)
    return bytes(a + b + background[i + j]
                 for i, a in enumerate(left) for j, b in enumerate(right))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def lane():
        return tuple(1 + pick(16) for _ in range(5))

    def background():
        # Stock awaiting another station, sometimes joined by a delivery.
        waiting = 1 + pick(36)
        arrival = 1 + pick(10)
        duration = 1 + pick(6)
        delivery = pick(13) if pick(2) else 0
        return tuple(waiting + (delivery if arrival <= t < arrival + duration else 0)
                     for t in range(11))

    standard = []
    for _ in range(7):
        # Twelve stores normally request the same pair of replenishment kits.
        left, right = lane(), lane()
        for _ in range(12):
            loads = list(left + right)
            if pick(5) == 0:
                # A stock shortage can reduce one tote in the kit.
                i = pick(10)
                loads[i] = 1 + pick(loads[i])
            standard.append(_grid(loads[:5], loads[5:], background()))
    custom = tuple(_grid(lane(), lane(), background()) for _ in range(84))
    return {'ordinary': ('toll', tuple(standard)), 'adverse': ('toll', custom)}


def _minimum(g):
    # Running column minima for the six possible counts from the second lane.
    a = g[0]
    b = a + g[1]
    c = b + g[2]
    d = c + g[3]
    e = d + g[4]
    f = e + g[5]
    for i in range(6, 36, 6):
        a += g[i]
        b = g[i + 1] + (a if a < b else b)
        c = g[i + 2] + (b if b < c else c)
        d = g[i + 3] + (c if c < d else d)
        e = g[i + 4] + (d if d < e else e)
        f = g[i + 5] + (e if e < f else f)
    return f


def special(payload):
    """Memoize the optimum relative to one fixed interleaving."""
    _, grids = payload
    unpack = int.from_bytes
    guard = unpack(b'\x00\x01' * 36, 'little')
    # Within a scan count, compare (i,j) with (i+1,j-1) for i<5, j>0.
    keep = unpack((b'\x00\x00' + b'\xff\x01' * 5) * 5, 'little')
    wide = bytearray(72)
    cache = {}
    answers = []
    for g in grids:
        wide[::2] = g
        cells = unpack(wide, 'little')
        # Five positions forward in row-major order equals 80 bits here.
        key = ((cells | guard) - (cells >> 80)) & keep
        # Serve the entire second lane first, then the first lane.
        reference = sum(g[:6]) + sum(g[11::6])
        adjustment = cache.get(key)
        if adjustment is None:
            adjustment = _minimum(g) - reference
            cache[key] = adjustment
        answers.append(reference + adjustment)
    return tuple(answers)
