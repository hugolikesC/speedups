import random


TITLE = "Model railway car arrivals by platform and time"
DESCRIPTION = "A model railway timetable lists cars by platform number and then by arrival minute, with most cars at one interchange and one or two at each outlying platform."


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    interchange_count = n - n // 3
    platform = 1
    while len(rows) < n:
        if len(rows) < interchange_count:
            cars = min(rng.randint(3, 7), interchange_count - len(rows))
        else:
            platform += 1
            cars = 2 if platform % 7 == 0 else 1

        # Cars on the same train share an arrival minute in the model week.
        minute = rng.randrange(7 * 24 * 60)
        for _ in range(min(cars, n - len(rows))):
            rows.append((platform, minute, f"C{len(rows) + 1:04d}"))

    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
