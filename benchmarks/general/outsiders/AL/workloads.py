"""Count feasible start dates and times for recurring studio reservations."""

from random import Random


def label():
    return ("Studio workshop series on a four-week calendar",
            "Five weekly intensive classes in a single calendar month")


def _plan(sessions):
    # Each session gives a day offset, a time relative to the first class,
    # and its duration in half-hour slots. Normalize to the earliest clock time.
    first = min(start for _, start, _ in sessions)
    return tuple((start - first + j, day) for day, start, length in sessions
                 for j in range(length))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    calendar = []
    for day in range(28):
        slots = bytearray(b"." * 18)
        # Existing bookings and setup holds can overlap. Weekends are busier.
        for _ in range(pick(3) + (day % 7 >= 5)):
            length = 2 + pick(5)
            start = pick(19 - length)
            slots[start:start + length] = b"#" * length
        calendar.append(bytes(slots))

    plans = []
    for _ in range(6):
        duration = 2 + pick(5)
        plans.append(_plan(tuple((7 * week, 0, duration)
                                 for week in range(2 + pick(3)))))
        # A long making session followed by a shorter finishing visit.
        plans.append(_plan(((0, 0, 4 + pick(4)),
                            (2 + pick(6), pick(5) - 2, 2 + pick(2)))))

    # Next month's calendar has only short opening or closing maintenance holds.
    month = []
    for _ in range(31):
        slots = bytearray(b"." * 18)
        if pick(4) == 0:
            length = 1 + pick(3)
            start = 0 if pick(2) else 18 - length
            slots[start:start + length] = b"#" * length
        month.append(bytes(slots))

    # Compare three lengths. One practical session needs extra cleanup time.
    base = 13 + pick(2)
    cleanup = pick(5)
    courses = tuple(_plan(tuple((7 * week, 0, length + (week == cleanup))
                                for week in range(5)))
                    for length in range(base, base + 3))
    return {"ordinary": ("floor", tuple(calendar), tuple(plans)),
            "adverse": ("floor", tuple(month), courses)}


def special(payload):
    """Share availability by session length across all plans in this calendar."""
    _, days, plans = payload
    width = len(days[0])
    height = len(days)
    table = bytes.maketrans(b".#", b"10")
    free = int(b"".join(days).translate(table)[::-1], 2)
    # One bit at the beginning of each day, without padding between days.
    first_slots = ((1 << (height * width)) - 1) // ((1 << width) - 1)
    spans = [0, free]
    answers = []
    for plan in plans:
        # Group only consecutive slots in input order. Unsorted plans are safe.
        x, y = plan[0]
        length = 1
        right, bottom = x, y
        sessions = []
        for u, v in plan[1:]:
            if u > right:
                right = u
            if v > bottom:
                bottom = v
            if v == y and u == x + length:
                length += 1
            else:
                sessions.append((x + y * width, length))
                x, y, length = u, v, 1
        sessions.append((x + y * width, length))
        if right >= width or bottom >= height:
            answers.append(0)
            continue

        # Exclude starts that would cross closing time or the calendar boundary.
        starts = (first_slots >> (bottom * width)) * ((1 << (width - right)) - 1)
        for offset, length in sessions:
            while len(spans) <= length:
                spans.append(spans[-1] & (free >> (len(spans) - 1)))
            starts &= spans[length] >> offset
            if not starts:
                break
        answers.append(starts.bit_count())
    return tuple(answers)
