"""Convert room booking revisions to quarter-hour calendar blocks."""

from random import Random


_SETUP = (0, 15, 30)
_RESET = (0, 10, 20)
_SEATS = (16, 20, 24, 32, 40, 48, 64)
_LENGTHS = (30, 45, 60, 75, 90, 120)


def compute(row):
    booking = row[0]
    status = row[6]
    if status == 2:
        return booking, 0, 0, 0, 0

    start = row[3] * 1440 + row[4]
    end = start + row[5]
    excess = 0
    if status == 1:
        layout = row[9]
        start -= _SETUP[layout] + 10 * row[10]
        end += _RESET[layout] + 20 * row[11]
        excess = row[7] - row[8]
        if excess < 0:
            excess = 0
    return booking, row[2], start // 15, (end + 14) // 15, excess


def special(rows, requests):
    """Fused batch conversion using unpacked snapshots and day-relative slots."""
    answers = []
    append = answers.append
    for booking, _, room, day, minute, length, status, guests, seats, layout, av, food in rows:
        if status == 2:
            append((booking, 0, 0, 0, 0))
            continue
        base = day * 96
        after = minute + length + 14
        if status == 1:
            minute -= _SETUP[layout] + 10 * av
            after += _RESET[layout] + 20 * food
            extra = guests - seats if guests > seats else 0
        else:
            extra = 0
        append((booking, room, base + minute // 15, base + after // 15, extra))
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def pick(n):
        return int(random() * n)

    archive = []
    feed = []
    for booking in range(1, 15):
        room = pick(len(_SEATS))
        day = 10 + 3 * booking + pick(2)
        minute = 480 + 5 * pick(97)
        duration = pick(len(_LENGTHS))
        guests = pick(12)
        layout, av, food = pick(3), pick(2), pick(2)
        status = 0
        confirm = 2 + pick(3)
        cancel = pick(6) == 0
        revisions = 28 + pick(17)
        stamp = pick(720)

        for rev in range(1, revisions + 1):
            if rev == confirm:
                status = 1
            elif rev == revisions and cancel:
                status = 2
            elif rev > 1:
                edit = pick(54)
                if edit == 0:
                    minute += 15 if minute < 900 else -15
                elif edit == 1:
                    duration = (duration + 1) % len(_LENGTHS)
                elif edit == 2:
                    room = (room + 1) % len(_SEATS)
                elif edit == 3:
                    layout = (layout + 1) % 3
                elif edit == 4:
                    av = 1 - av
                elif edit == 5:
                    food = 1 - food
                elif guests and pick(6) == 0:
                    guests -= 1
                else:
                    guests += 1
            snapshot = (booking, rev, room + 1, day, minute, _LENGTHS[duration],
                        status, guests, _SEATS[room], layout, av, food)
            archive.append(snapshot)
            stamp += 1 + pick(180)
            feed.append((stamp, snapshot))
    feed.sort()
    return {"ordinary": (tuple(archive), ()),
            "adverse": (tuple(row for _, row in feed), ())}
