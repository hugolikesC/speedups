"""Export complete room status pages from daily reservation calendars."""

from bisect import bisect_right
from random import Random


CLOSED, BOOKED, RESET, SHORT_GAP, AVAILABLE = 0, 1, 2, 3, 4


def compute(row):
    now, room, seats = row[0], row[1], row[2]
    opening = row[3]
    if now < opening:
        return now, room, seats, CLOSED, opening, 0
    limit = row[4]
    if now >= limit:
        return now, room, seats, CLOSED, -1, 0

    reset = row[5]
    for i in range(7, 7 + 2 * row[6], 2):
        start = row[i]
        if now < start:
            limit = start
            break
        end = row[i + 1]
        if now < end:
            return now, room, seats, BOOKED, end, 0
        if now < end + reset:
            return now, room, seats, RESET, end + reset, 0

    minutes = (limit - now - reset) // 15 * 15
    if minutes < 15:
        return now, room, seats, SHORT_GAP, limit, 0
    return now, room, seats, AVAILABLE, limit, minutes


def special(rows, requests):
    """Locate each snapshot among the sorted reservation endpoints in place."""
    out = []
    for row in rows:
        now, room, seats = row[0], row[1], row[2]
        if now < row[3]:
            out.append((now, room, seats, CLOSED, row[3], 0))
            continue
        close = row[4]
        if now >= close:
            out.append((now, room, seats, CLOSED, -1, 0))
            continue

        stop = 7 + 2 * row[6]
        i = bisect_right(row, now, 7, stop)
        if i % 2 == 0:  # An end is the next endpoint.
            out.append((now, room, seats, BOOKED, row[i], 0))
            continue
        reset = row[5]
        if i > 7 and row[i - 1] + reset > now:
            out.append((now, room, seats, RESET, row[i - 1] + reset, 0))
            continue
        limit = close if i == stop else row[i]
        free = limit - reset - now
        if free >= 15:
            out.append((now, room, seats, AVAILABLE, limit, free - free % 15))
        else:
            out.append((now, room, seats, SHORT_GAP, limit, 0))
    return tuple(out)


def _calendar(room, seats, opening, close, reset, bookings):
    times = tuple(t for pair in sorted(bookings) for t in pair)
    return (room, seats, opening, close, reset, len(bookings)) + times + (-1,) * (12 - len(times))


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    office, conference = [], []
    for index in range(24):
        room = 101 + 100 * (index // 12) + index % 12
        seats = (4, 6, 8, 12, 16, 24)[pick(6)]
        reset = 5 * pick(4)
        opening = 480 + 30 * pick(3)
        close = 1020 + 30 * pick(3)

        # Accept requests in arrival order if the room can be reset in time.
        bookings = []
        for _ in range(pick(12)):
            length = (30, 45, 60, 90)[pick(4)]
            start = opening + 15 * pick(1 + (close - opening - length - reset) // 15)
            end = start + length
            if all(end + reset <= a or b + reset <= start for a, b in bookings):
                bookings.append((start, end))
                if len(bookings) == 6:
                    break
        office.append(_calendar(room, seats, opening, close, reset, bookings))

        # Each of six conference sessions has a staggered start and duration.
        sessions = []
        for slot in range(540, 1080, 90):
            start = slot + 5 * pick(4)
            sessions.append((start, start + 45 + 5 * pick(4)))
        conference.append(_calendar(room, seats, 540, 1080, reset, sessions))

    return {
        "ordinary": (tuple((t,) + r for t in range(465, 1126, 30) for r in office), ()),
        "adverse": (tuple((t,) + r for t in range(840, 1080, 10) for r in conference), ()),
    }
