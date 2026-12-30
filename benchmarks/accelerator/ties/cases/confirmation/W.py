"""Weekly movie listings from a chain of eight-screen cinemas."""

import random


TITLE = "Weekly cinema showtimes by screening day and start time"
DESCRIPTION = "A cinema chain sorts its weekly listings by day and local start minute, keeping simultaneous shows in feed order."


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    boundaries = []
    for day in range(1, 8):
        daily = []
        for show in range((n + 7 - day) // 7):
            auditorium, session = divmod(show, 5)
            cinema, screen = divmod(auditorium, 8)
            minute = 600 + 165 * session + 15 * rng.randrange(4)
            film = rng.randint(1, 24)
            daily.append((day, minute, cinema + 1, screen + 1, film))
        rng.shuffle(daily)
        if rows and daily:
            boundaries.append(len(rows))
        rows.extend(daily)

    # A pair of listings can arrive out of order where two daily feeds meet.
    for i in rng.sample(boundaries, min(2, n // 7)):
        rows[i - 1], rows[i] = rows[i], rows[i - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
