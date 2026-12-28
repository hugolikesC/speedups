"""Fare previews on successive public departure-board updates."""

from random import Random


def compute(row):
    """Return adult and concession fares in cents, or an unavailable pair."""
    if row[8]:
        return (-1, -1)
    if row[3] == 0:
        return (250, 130)
    adult = 260 + 70 * abs(row[5] - row[4])
    if row[6]:
        minute = row[7]
        if 420 <= minute < 570 or 960 <= minute < 1110:
            adult += 50
    adult = min(adult, 600)
    return adult, ((adult + 19) // 20) * 10


def special(rows, requests):
    """Keep the last rail quote by zones, day type and scheduled departure."""
    answers = []
    last = None
    for row in rows:
        if row[8]:
            answers.append((-1, -1))
        elif row[3] == 0:
            answers.append((250, 130))
        else:
            key = row[4:8]
            if key != last:
                quote = compute(row)
                last = key
            answers.append(quote)
    return tuple(answers)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    histories = []
    for i in range(12):
        trip = 1000 + 100 * i + draw(100)
        origin = 200 + 8 * i + draw(4)
        destination = 204 + 8 * i + draw(4)
        rail = int(i % 3 != 0)
        weekday = int(i < 9)
        scheduled = (450, 690, 1020, 495)[i // 3] + draw(40) - 20
        origin_zone = 1 + draw(8)
        destination_zone = 1 + draw(8)
        # Two provisional zone assignments and a timetable correction.
        if i in (1, 5, 7):
            origin_zone = 1 + draw(5)
            destination_zone = origin_zone + 1
        if i == 7:
            scheduled = 955 + draw(5)
        revision = 12 + draw(20)
        delay = draw(6)
        bay = 1 + draw(8)
        updates = []
        for tick in range(48):
            if tick == revision:
                if i in (1, 5):
                    destination_zone += 1
                elif i == 7:
                    scheduled += 6
                else:
                    bay = bay % 8 + 1
            cancelled = int(i in (3, 11) and tick >= revision)
            delay = max(0, delay + draw(3) - 1)
            predicted = -1 if cancelled else scheduled + delay
            updates.append((trip, origin, destination, rail, origin_zone,
                            destination_zone, weekday, scheduled, cancelled,
                            predicted, bay))
        histories.append(updates)

    ordinary = tuple(row for history in histories for row in history)
    adverse = tuple(row for batch in zip(*histories) for row in batch)
    return {"ordinary": (ordinary, ()), "adverse": (adverse, ())}
