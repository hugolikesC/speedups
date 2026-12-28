"""Label clearance along a single horizontal transit diagram."""

from bisect import bisect_right
from operator import itemgetter
from random import Random


def label():
    return ("Count stop names that fit on a transit diagram at several clearances",
            "Compare two label clearances after resizing a compact transit diagram")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def boxes(n, em, spacing):
        # Each stop has a fixed center. Width includes a half-em margin per side.
        center = 8 * em
        result = []
        for _ in range(n):
            letters = 3 + pick(10)
            width = em + sum(em // 3 + pick(em // 2 + 1) for _ in range(letters))
            left = center - width // 2
            result.append((left, left + width, 1))
            center += spacing + pick(spacing)
        return tuple(result)

    # Preview the current setting, then show every whole-pixel choice up to 2 em.
    em = 11 + pick(6)
    strip = boxes(48 + pick(17), em, 18 + pick(10))
    options = (pick(em + 1),) + tuple(range(2 * em + 1))

    # The editor needs just the old and proposed settings on the resized strip.
    compact = boxes(22 + pick(11), em, 11 + pick(7))
    current = 3 + pick(6)
    return {"ordinary": ("schedule", strip, options),
            "adverse": ("schedule", compact, (current, current + 1 + pick(3)))}


def _count(ordered, gap):
    earliest = 0
    count = 0
    for left, right, _ in ordered:
        if left >= earliest:
            count += 1
            earliest = right + gap
    return count


def _weighted(ordered, gap):
    # Record only right endpoints where the best attainable score increases.
    ends, scores = [], [0]
    for left, right, value in ordered:
        candidate = value + scores[bisect_right(ends, left - gap)]
        if candidate > scores[-1]:
            ends.append(right)
            scores.append(candidate)
    return scores[-1]


def special(payload):
    """Return the maximum visible label score for each requested clearance."""
    kind, boxes, gaps = payload
    if kind != "schedule":
        raise ValueError("Expected one-dimensional label intervals")
    if not gaps or not boxes:
        return (0,) * len(gaps)
    ordered = sorted(boxes, key=itemgetter(1))
    weight = ordered[0][2]
    equal = all(value == weight for _, _, value in ordered)
    values = {}
    for gap in gaps:
        if gap not in values:
            values[gap] = (_count(ordered, gap) * weight if equal else
                           _weighted(ordered, gap))
    return tuple(map(values.__getitem__, gaps))
