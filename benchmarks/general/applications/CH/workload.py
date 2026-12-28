"""Measure out-of-order pairs in a building maintenance route."""

from random import Random


def scan(data):
    """Summarize every finished row. A final exclamation mark means priority."""
    routine = priority = pairs = start = 0
    find, count = data.find, data.count
    while True:
        mark = find(b"!\n", start)
        if mark < 0:
            break
        routine += count(b"\n", start, mark)
        pairs += routine
        priority += 1
        start = mark + 2
    routine += count(b"\n", start)
    return routine, priority, pairs, data[:1], data[-1:]


def merge(a, b):
    left_r, left_p, left_pairs, first, left_end = a
    right_r, right_p, right_pairs, right_start, last = b
    if left_end == b"!" and right_start == b"\n":
        # The right fragment counted its leading newline as a routine row.
        # It no longer precedes each of the right fragment's priority rows
        # as a routine row, so remove those pairs before combining.
        right_pairs -= right_p
        right_r -= 1
        right_p += 1
    return (left_r + right_r, left_p + right_p,
            left_pairs + right_pairs + left_r * right_p,
            first or right_start, last or left_end)


class _ByGap:
    __slots__ = ()

    def apply(self, data):
        # Only gaps ending in a priority marker contribute a new set of pairs.
        gaps = data.split(b"!\n")
        tail = gaps.pop()
        routine = pairs = 0
        for gap in gaps:
            routine += gap.count(b"\n")
            pairs += routine
        routine += tail.count(b"\n")
        return routine, len(gaps), pairs, data[:1], data[-1:]


def special():
    return _ByGap()


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def reschedule(visits):
        origin = draw(len(visits))
        dest = (origin + 1 + draw(len(visits) - 1)) % len(visits)
        visits.insert(dest, visits.pop(origin))

    kinds = ("paint", "sign", "shade", "lamp", "trim", "shelf", "tile")
    buildings = []
    ticket = 10000 + draw(10000)
    for site in range(1, 10 + draw(4)):
        floors = []
        for floor in range(1, 6 + draw(4)):
            visits = []
            for _ in range(6 + draw(6)):
                task = kinds[draw(len(kinds))]
                minutes = 5 * (1 + draw(9))
                line = f"W{ticket}\tB{site:02d}-F{floor:02d}\t{task}\t{minutes}\t"
                # A fixed service window approaches as the planner revises the route.
                visits.append((line.encode("ascii"), draw(180) - 7))
                ticket += 1
            floors.append(visits)
        buildings.append(floors)

    snapshots = []
    for revision in range(20 + draw(9)):
        if revision:
            if draw(3) == 0:
                reschedule(buildings)
            else:
                reschedule(buildings[draw(len(buildings))])
        snapshots.append(b"".join(
            line + (b"!\n" if due <= revision else b".\n")
            for floors in buildings for visits in floors for line, due in visits
        ))
    return {"Building maintenance route priority inversions": tuple(snapshots)}
