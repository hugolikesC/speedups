import random
from datetime import date, timedelta


TITLE = "Small theatre performance dates and opening times"
DESCRIPTION = (
    "A small theatre sorts shuffled performances by date, then by the time doors "
    "open, calculated from the curtain time and admission lead in minutes."
)


def make(n, seed):
    rng = random.Random(seed)
    start = date(1990, 1, 2) + timedelta(weeks=rng.randrange(52))
    rows = []
    production = 0
    while len(rows) < n:
        production += 1
        weeks = rng.randint(4, 6)
        curtain = rng.choice(("19:00", "19:30", "20:00"))
        evening = f"{curtain}|{rng.choice((20, 30, 45))}"
        # Tuesday through Saturday evenings and a closing Saturday matinee.
        for slot in range(min(5 * weeks, n - len(rows))):
            week, day = divmod(slot, 5)
            performance = start + timedelta(weeks=week, days=day)
            rows.append((performance.isoformat(), evening, production))
        if len(rows) < n:
            matinee = rng.choice(("13:30|30", "14:00|20", "14:30|45"))
            rows.append((rows[-1][0], matinee, production))
        start += timedelta(weeks=weeks + 1)
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    curtain, lead = row[1].split("|")
    hour, minute = curtain.split(":")
    return 60 * int(hour) + int(minute) - int(lead)


def limit(n):
    return max(1, n // 10)
