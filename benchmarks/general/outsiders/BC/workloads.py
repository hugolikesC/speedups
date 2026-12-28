"""Agenda editor reporting four milestone times for each conference talk."""

from random import Random


def label():
    return ("Preview room schedules while revising and reordering conference talks",
            "Compare a range of turnaround times across the entire conference")


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    rooms = []
    rows = []
    for _ in range(12):
        first = len(rows)
        opening = 540 + 5 * pick(4)
        for slot in range(9 + pick(4)):
            rows.append((opening if slot == 0 else None, 5, 1 + pick(3),
                         (12, 15, 18, 20)[pick(4)], 3 + pick(5)))
        rooms.append((first, len(rows)))

    initial = tuple(rows)
    n = len(rows)
    edits = [((), n)]
    for turn in range(24):
        first, stop = rooms[pick(len(rooms))]
        action = pick(3)
        if action == 0:
            # Exchange neighboring talks. The opening time stays with the room.
            i = first + pick(stop - first - 1)
            x, y = rows[i], rows[i + 1]
            rows[i], rows[i + 1] = (x[0],) + y[1:], (y[0],) + x[1:]
            patch = ((i, rows[i]), (i + 1, rows[i + 1]))
        else:
            i = first + pick(stop - first)
            anchor, gap, intro, talk, discussion = rows[i]
            if action == 1:
                # Move a minute between the talk and questions.
                shift = 1 if talk > 10 else -1
                talk -= shift
                discussion += shift
            else:
                # A revised speaking slot can move later talks in this room.
                talk += 2 if talk < 20 else -2
            rows[i] = (anchor, gap, intro, talk, discussion)
            patch = ((i, rows[i]),)
        edits.append((patch, stop))
        if turn % 6 == 5:
            edits.append(((), n))

    sweep = [((), n)]
    shortest = 2 + pick(3)
    for gap in range(shortest, shortest + 8):
        patch = tuple((i, (row[0], gap) + row[2:]) for i, row in enumerate(initial))
        sweep.append((patch, n))

    return {"ordinary": ("sensor", initial, tuple(edits)),
            "adverse": ("sensor", initial, tuple(sweep))}


def special(payload):
    """Refresh changed room suffixes when they enter the requested prefix."""
    _, initial, requests = payload
    rows = list(initial)
    n = len(rows)
    openings = bytearray(row[0] is not None for row in rows)
    dirty = bytearray(b"\x01") * n
    times = [None] * n
    answers = []

    for patch, k in requests:
        for i, row in patch:
            rows[i] = row
            openings[i] = row[0] is not None
            dirty[i] = 1

        i = dirty.find(1, 0, k)
        while i >= 0:
            stop = openings.find(1, i + 1)
            if stop < 0:
                stop = n
            start = rows[i][0]
            if start is None:
                start = times[i - 1][3] if i else 0
            # Cache the remainder of this room even for a partial preview.
            for j in range(i, stop):
                _, gap, intro, talk, questions = rows[j]
                a = start + gap
                b = a + intro
                c = b + talk
                start = c + questions
                times[j] = (a, b, c, start)
            dirty[i:stop] = bytes(stop - i)
            i = dirty.find(1, stop, k)
        answers.append(tuple(times) if k == n else tuple(times[:k]))
    return tuple(answers)
