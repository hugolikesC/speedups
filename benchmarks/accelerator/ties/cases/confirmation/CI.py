import random


TITLE = "Short-term weather summaries by station and forecast hour"
DESCRIPTION = (
    "Local and regional temperature and rain forecasts are ordered by station "
    "number and then by hours ahead, preserving feed order for ties."
)


def make(n, seed):
    rng = random.Random(seed)
    slots = ((1, "local"), (1, "regional"), (3, "local"), (3, "regional"))
    rows = []
    for start in range(0, n, 4):
        station = 1000 + start // 4
        # Temperature and hourly trend use tenths of a degree Celsius.
        base = rng.randint(-50, 310)
        trend = rng.randint(-3, 3)
        rain = rng.randint(10, 90)
        for hours, source in slots[:n - start]:
            temperature = base + hours * trend + rng.randint(-3, 3)
            rain_percent = rain + rng.randint(-10, 10)
            rows.append((station, hours, source, temperature, rain_percent))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
