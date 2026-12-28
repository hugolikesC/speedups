"""Room calendar entries and staffing exceptions, one answer per occurrence."""

from random import Random


def _outside(start, end, opens, closes, short):
    """Clip the bar to office hours and count occupied minutes on either side."""
    if end <= opens:
        return 1, opens, opens, end - start, 0, short
    if start >= closes:
        return 1, closes, closes, 0, end - start, short
    early = late = 0
    if start < opens:
        early = opens - start
        start = opens
    if end > closes:
        late = end - closes
        end = closes
    return 1, start, end, early, late, short


def compute(row):
    """Return status, visible bounds, early and late minutes, and missing seats."""
    kind = row[4]
    if kind == 0:
        return 0, 0, 0, 0, 0, 0
    opens = row[9]
    closes = row[10]
    if kind == 2:
        return 2, opens, closes, 0, 0, 0
    start = row[5] - row[7]
    end = row[6] + row[8]
    short = row[11] - row[12]
    if short < 0:
        short = 0
    if start < opens or end > closes:
        return _outside(start, end, opens, closes, short)
    return 1, start, end, 0, 0, short


def special(rows, requests):
    """Unpack records directly and handle ordinary meetings in the loop."""
    out = []
    for (_, _, _, _, kind, start, end, setup, reset, opens, closes,
         guests, seats) in rows:
        if kind == 1:
            start -= setup
            end += reset
            short = guests - seats if guests > seats else 0
            if start >= opens and end <= closes:
                out.append((1, start, end, 0, 0, short))
            else:
                out.append(_outside(start, end, opens, closes, short))
        elif kind == 2:
            out.append((2, opens, closes, 0, 0, 0))
        else:
            out.append((0, 0, 0, 0, 0, 0))
    return tuple(out)


def _calendar(departments, draw, public_events):
    def pick(n):
        return int(draw() * n)

    rows = []
    for department, opens, closes, capacities in departments:
        # A few departments have one weekly meeting with a standing room assignment.
        if department % 3 == 0:
            day = pick(5)
            room = 1 + pick(2)
            start = 570 + 30 * pick(11)
            seats = capacities[room - 1]
            people = 2 + pick(seats - 1)
            for week in range(3):
                rows.append((department, day + 7 * week, room, department // 3,
                             1, start, start + 60, 10, 5, opens, closes,
                             people, seats))

        # Each one-off is a calendar request, independent of other requests.
        one_offs = (16 if public_events else 8) + pick(9)
        for _ in range(one_offs):
            day = 7 * pick(3) + pick(5)
            room = 1 + pick(2)
            seats = capacities[room - 1]
            state = pick(20)
            if state == 0:
                # Maintenance blocks the whole business day.
                rows.append((department, day, room, 0, 2, 0, 1440, 0, 0,
                             opens, closes, 0, seats))
                continue
            if public_events:
                start = 360 + 5 * pick(169)
                duration = 30 + 15 * pick(9)
                setup = 15 + 5 * pick(13)
                reset = 5 + 5 * pick(9)
                people = seats // 2 + pick(seats + 1)
            else:
                start = 480 + 15 * pick(36)
                duration = (30, 30, 45, 60, 60, 90, 120)[pick(7)]
                setup = 5 * pick(4)
                reset = 5 * pick(4)
                people = 1 + pick(seats + 2)
            # Withdrawn requests retain their original booking details.
            kind = 0 if state == 1 else 1
            rows.append((department, day, room, 0, kind, start,
                         start + duration, setup, reset, opens, closes,
                         people, seats))

    rows.sort(key=lambda r: (r[0], r[1], r[2], r[5]))
    return tuple(rows), ()


def cases(seed):
    """Two three-week exports for the same set of independent departments."""
    draw = Random(seed).random
    departments = []
    for department in range(1, 25):
        opens = 450 + 30 * int(draw() * 4)
        closes = 990 + 30 * int(draw() * 4)
        small = (4, 6, 8, 10, 12)[int(draw() * 5)]
        large = (16, 18, 20, 24, 30, 36)[int(draw() * 6)]
        departments.append((department, opens, closes, (small, large)))
    return {
        "ordinary": _calendar(departments, draw, False),
        "adverse": _calendar(departments, draw, True),
    }
