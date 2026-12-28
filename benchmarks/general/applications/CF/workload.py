"""Audit priority inversions in successive archive digitization queues."""

from random import Random


_ROUTINE = b"\x1eR"
_EXPRESS = b"\x1eE"


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    series = ("Bulletin", "Circular", "FloorPlan", "Report", "Manual", "Catalog")

    def record(number):
        priority = _EXPRESS if draw(12) == 0 else _ROUTINE
        kind = series[draw(len(series))]
        box = 1 + draw(800)
        pages = 1 + draw(240)
        body = f"{number:07d}\t{kind}\t{box:04d}\t{pages}\n"
        return priority + body.encode("ascii")

    start = 1000000 + draw(8000000)
    next_id = start + 640 + draw(161)
    queue = [record(i) for i in range(start, next_id)]
    snapshots = [b"".join(queue)]
    for _ in range(27 + draw(9)):
        # Finish a few packets and register newly arrived boxes.
        del queue[:1 + draw(4)]
        for _ in range(1 + draw(5)):
            queue.append(record(next_id))
            next_id += 1
        # Priority changes and physical moves need not happen together.
        for _ in range(1 + draw(4)):
            i = draw(len(queue))
            row = queue[i]
            if row.startswith(_EXPRESS):
                queue[i] = _ROUTINE + row[2:]
            else:
                queue[i] = _EXPRESS + row[2:]
                if draw(2):
                    queue.insert(draw(12), queue.pop(i))
        snapshots.append(b"".join(queue))
    return {"Archive digitization queue audit": tuple(snapshots)}


def scan(data):
    """Routine count, express count, inversions and two raw boundary bytes."""
    routine = express = inversions = start = 0
    while True:
        end = data.find(_EXPRESS, start)
        if end < 0:
            routine += data.count(_ROUTINE, start)
            break
        routine += data.count(_ROUTINE, start, end)
        inversions += routine
        express += 1
        start = end + 2
    return routine, express, inversions, data[:1], data[-1:]


def merge(a, b):
    ar, ae, ai, first_a, last_a = a
    br, be, bi, first_b, last_b = b
    # At most one two-byte header straddles the join.
    header = last_a + first_b
    middle_r = header == _ROUTINE
    middle_e = header == _EXPRESS
    pairs = ai + bi + ar * (be + middle_e) + middle_r * be
    return (ar + br + middle_r, ae + be + middle_e, pairs,
            first_a or first_b, last_b or last_a)


class _Audit:
    __slots__ = ()

    def apply(self, data):
        # Each gap after the first starts just after one express marker.
        gaps = data.split(_EXPRESS)
        routine = inversions = 0
        for gap in gaps:
            inversions += routine
            routine += gap.count(_ROUTINE)
        return routine, len(gaps) - 1, inversions, data[:1], data[-1:]


def special():
    return _Audit()
