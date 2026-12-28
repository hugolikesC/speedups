"""Live room and time suggestions for a meeting editor."""

from random import Random


def compute(row):
    start = row[0]
    duration = row[1]
    if row[4]:
        seats = row[9]
        setup, cleanup = 10, 5
    else:
        seats = row[8]
        setup, cleanup = 0, 0

    spare = seats - row[2]
    issues = 1 if spare < 0 else 0
    if row[3] and not row[10]:
        issues |= 2
    if row[5] and not row[11]:
        issues |= 4

    begin = start - setup
    end = start + duration + cleanup
    left, right = row[6], row[7]
    if begin < left or end > right:
        issues |= 8

    if issues & 7:
        suggestion = -1
    elif issues == 0:
        suggestion = start
    else:
        earliest = left + setup
        latest = right - duration - cleanup
        if earliest > latest:
            suggestion = -1
        elif start < earliest:
            suggestion = earliest
        else:
            suggestion = latest
    return issues, spare, begin, end, suggestion


def special(rows, requests):
    """Unpack each snapshot once and compute the preview in one pass."""
    previews = []
    for (start, duration, onsite, remote, workshop, board, left, right,
         normal, arranged, camera, whiteboard) in rows:
        if workshop:
            spare = arranged - onsite
            begin, end = start - 10, start + duration + 5
        else:
            spare = normal - onsite
            begin, end = start, start + duration

        flags = 1 if spare < 0 else 0
        if remote and not camera:
            flags += 2
        if board and not whiteboard:
            flags += 4

        move = left - begin
        slack = right - end
        if flags or move > slack:
            suggestion = -1
        elif move > 0:
            suggestion = start + move
        elif slack < 0:
            suggestion = start + slack
        else:
            suggestion = start
        if move > 0 or slack < 0:
            flags += 8
        previews.append((flags, spare, begin, end, suggestion))
    return tuple(previews)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def meeting():
        return [540 + 15 * pick(25), (30, 45, 60, 90)[pick(4)], 1 + pick(12),
                (0, 0, 1, 2, 3)[pick(5)], pick(2), pick(2)]

    def room(start):
        # The calendar supplies a nearby free interval for each candidate.
        left = max(480, start - 15 * (pick(8) - 1))
        right = min(1080, start + 15 * (2 + pick(7)))
        normal = (4, 6, 8, 10, 12, 16, 20, 24)[pick(8)]
        arranged = normal - 1 - pick(normal // 2)
        return left, right, normal, arranged, int(pick(4) != 0), int(pick(5) != 0)

    def edit(options):
        field = (0, 0, 1, 2, 2, 3, 4, 5)[pick(8)]
        if field >= 4:
            options[field] ^= 1
            return
        low, high, step = ((480, 960, 5), (15, 120, 15), (1, 24, 1), (0, 12, 1))[field]
        old = options[field]
        change = step if pick(2) else -step
        options[field] = old + change if low <= old + change <= high else old - change

    ordinary = []
    for _ in range(16):
        options = meeting()
        choices = tuple(room(options[0]) for _ in range(4))
        selected = 0
        ordinary.append(tuple(options) + choices[selected])
        for _ in range(11 + pick(7)):
            if pick(8) == 0:
                selected = (selected + 1 + pick(3)) % len(choices)
            else:
                edit(options)
            ordinary.append(tuple(options) + choices[selected])

    adverse = []
    for _ in range(6):
        options = meeting()
        choices = tuple(room(options[0]) for _ in range(10))
        for preview in range(5 + pick(3)):
            if preview:
                edit(options)
            adverse.extend(tuple(options) + choice for choice in choices)
    return {"ordinary": (tuple(ordinary), ()), "adverse": (tuple(adverse), ())}
