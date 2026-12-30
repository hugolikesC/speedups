import random


TITLE = "Model workshop bench queue by latest start"
DESCRIPTION = (
    "The workshop board shows up to twelve jobs by the latest quarter-hour start "
    "that allows bench work and drying before pickup. Within a slot, shorter bench "
    "jobs come first and equal durations keep intake order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Operation, base bench minutes and unattended drying minutes.
    tasks = (
        ("dry fit", 20, 0),
        ("glazing", 25, 45),
        ("base coat", 40, 90),
        ("decals", 20, 60),
        ("weathering", 50, 30),
    )
    days = max(1, (n + 19) // 20)
    first_ticket = rng.randrange(10000, 90000)
    rows = []
    for i in range(n):
        task, base, drying = rng.choice(tasks)
        bench = base + 5 * rng.randrange(5)
        # Pickup is four to eight hours after opening on the assigned day.
        pickup = 1440 * rng.randrange(days) + 60 * rng.randint(4, 8)
        rows.append((pickup, bench, drying, task, first_ticket + i))
    return tuple(rows)


def primary(row):
    return (row[0] - row[1] - row[2]) // 15


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 12)
