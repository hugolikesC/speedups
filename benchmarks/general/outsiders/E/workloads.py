"""Compare integer carriage travel for pen plotter proofs."""

from math import isqrt
from random import Random


def label():
    return ("Plotter proofs with a highlighted tile and a revised stroke order",
            "Hatch density changes on independent plotter tiles")


def _patterns(pick):
    points = [(0, 0)]
    tiles = []
    for tile in range(6):
        left = 24 + 130 * (tile % 3) + pick(5)
        top = 24 + 110 * (tile // 3) + pick(5)
        width = 86 + pick(15)
        strokes = []
        for band in range(3):
            # Sample an open parabolic arc in integer plotter steps.
            segments = 6 + pick(5)
            height = 9 + pick(12)
            y = top + 28 * band
            first = len(points)
            for t in range(segments + 1):
                rise = 4 * height * t * (segments - t) // (segments * segments)
                points.append((left + t * width // segments, y + rise))
            strokes.append((first, len(points) - 1))
        tiles.append(tuple(strokes))

    home = (0, 0)
    # Original file groups all first bands together, then all second bands.
    base = (home,) + tuple(tile[i] for i in (0, 1) for tile in tiles) + (home,)
    requests = []
    for highlight in range(len(tiles)):
        # The edit groups strokes by tile in a back-and-forth row traversal.
        path = [home]
        for j in (0, 1, 2, 5, 4, 3):
            for band in range(3 if j == highlight else 2):
                a, b = tiles[j][band]
                path.append((b, a) if band == 1 else (a, b))
        path.append(home)
        requests.append((base, tuple(path)))
    return "trail", tuple(points), tuple(requests)


def _hatching(pick):
    points = [(0, 0)]
    requests = []
    for tile in range(6):
        left = 15 + 130 * (tile % 3)
        top = 15 + 100 * (tile // 3)
        right = left + 75 + pick(36)
        height = 58 + pick(26)
        lines = 7 + pick(4)
        plans = []
        for count in (lines, lines + 2 + pick(3)):
            path = [(0, 0)]
            for i in range(count):
                y = top + (2 * i + 1) * height // (2 * count)
                a = len(points)
                points.extend(((left, y), (right, y)))
                path.append((a + 1, a) if i % 2 else (a, a + 1))
            path.append((0, 0))
            plans.append(tuple(path))
        requests.append(tuple(plans))
    return "trail", tuple(points), tuple(requests)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    return {"ordinary": _patterns(pick), "adverse": _hatching(pick)}


def _line(p, q):
    x, y = p[0] - q[0], p[1] - q[1]
    return isqrt(x * x + y * y)


def _scan(points, path, counts, sign):
    """Count longer strokes by undirected span and measure other moves."""
    total = 0
    last = None
    for a, b in path:
        if last is not None and last != a:
            total += _line(points[last], points[a])
        if abs(a - b) == 1:
            total += _line(points[a], points[b])
        elif a != b:
            stroke = (a, b) if a < b else (b, a)
            copies = counts.get(stroke, 0) + sign
            if copies:
                counts[stroke] = copies
            else:
                del counts[stroke]
        last = b
    return total


def special(payload):
    """Return each new travel distance minus the corresponding old one."""
    kind, points, requests = payload
    if kind != "trail":
        raise ValueError("Expected a trail payload")
    previous = None
    removed = {}
    before = 0
    lengths = {}
    answers = []
    for old, new in requests:
        if old != previous:
            removed.clear()
            before = _scan(points, old, removed, -1)
            previous = old
        counts = removed.copy()
        delta = _scan(points, new, counts, 1) - before
        for stroke, copies in counts.items():
            length = lengths.get(stroke)
            if length is None:
                lo, hi = stroke
                length = sum(_line(points[i], points[i + 1]) for i in range(lo, hi))
                lengths[stroke] = length
            delta += copies * length
        answers.append(delta)
    return tuple(answers)
