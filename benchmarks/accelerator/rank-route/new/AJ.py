import random

TITLE = "Woodwind repair queue by time left to start"
DESCRIPTION = (
    "The shop reviews up to eight repairs with the fewest working days to spare "
    "after allowing for bench time before pickup. Earlier check-ins break ties."
)


def make(n, seed):
    rng = random.Random(seed)
    instruments = ("flute", "clarinet", "oboe", "bassoon", "alto saxophone")
    jobs = (
        ("adjust keywork", 1, 1),
        ("replace worn pads", 1, 2),
        ("repair leaks", 1, 2),
        ("repad and regulate", 3, 5),
        ("full overhaul", 5, 8),
    )
    rows = []
    for slot in range(1, n + 1):
        instrument = rng.choice(instruments)
        repair, low, high = rng.choice(jobs)
        # Dates are working-day offsets from this morning.
        check_in = -rng.randrange(14)
        pickup = rng.randint(1, 12)
        bench_days = rng.randint(low, high)
        rows.append((check_in, pickup, bench_days, instrument, repair, f"R{slot:04d}"))
    return tuple(rows)


def primary(row):
    return row[1] - row[2]


def secondary(row):
    return row[0]


def limit(n):
    return min(n, 8)
