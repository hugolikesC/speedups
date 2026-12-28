"""First photo matching a local capture day and a page frame."""

from random import Random


def project(row):
    utc, offset, width, height, turns = row
    day = (utc + offset) // 1440
    if turns & 1:
        width, height = height, width
    shape = 2 if width == height else int(width < height)
    return 3 * day + shape


def special(rows, requests):
    """Index only the day and frame combinations needed by this batch."""
    pending = {}
    for key in requests:
        day, shape = divmod(key, 3)
        pending.setdefault(day, set()).add(shape)

    first = {}
    for i, (utc, offset, w, h, turns) in enumerate(rows):
        day = (utc + offset) // 1440
        shapes = pending.get(day)
        if shapes is None:
            continue
        shape = 2 if w == h else (w < h) ^ (turns & 1)
        if shape in shapes:
            first[3 * day + shape] = i
            shapes.remove(shape)
            if not shapes:
                del pending[day]
                if not pending:
                    break
    return tuple(first.get(key, -1) for key in requests)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # One imported shoot per week, latest import first.
    end = 500 + pick(84)
    days = tuple(end - 7 * i - pick(3) for i in range(36))
    zones = (-480, -300, 0, 60, 330, 540, 600)
    crops = ((6000, 4000), (4000, 3000), (3600, 3600), (5120, 2880))
    rotations = (0, 0, 0, 0, 1, 1, 2, 3)
    photos = []
    for day in days:
        offset = zones[pick(len(zones))]
        start = day * 1440 + pick(1332) - offset
        for j in range(16 + pick(21)):
            utc = start + 3 * j + pick(3)
            width, height = crops[pick(len(crops))]
            photos.append((utc, offset, width, height, rotations[pick(len(rotations))]))
    rows = tuple(photos)

    # Open on the next day, compare all three frames on the latest shoot,
    # then browse recent shoots, sometimes undoing a change of frame.
    ordinary = [3 * (days[0] + 1)]
    ordinary.extend(3 * days[0] + shape for shape in range(3))
    frame = 2
    for day in days[1:18]:
        ordinary.append(3 * day + frame)
        if pick(3):
            previous = frame
            frame = (frame + 1 + pick(2)) % 3
            ordinary.append(3 * day + frame)
            if pick(3) == 0:
                frame = previous
                ordinary.append(3 * day + frame)

    # Start at the oldest shoot and step forward one calendar day at a time.
    oldest = days[-1]
    adverse = [3 * oldest + shape for shape in range(3)]
    for step in range(1, len(ordinary) - 2):
        adverse.append(3 * (oldest + step) + 2)
    return {"ordinary": (rows, tuple(ordinary)), "adverse": (rows, tuple(adverse))}
