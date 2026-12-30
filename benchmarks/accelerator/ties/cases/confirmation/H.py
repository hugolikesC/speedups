import random

TITLE = "Six-aisle conveyor loading order"
DESCRIPTION = (
    "Loaders reorder a latest-first log from six aisles by ascending conveyor "
    "slot and then by the length of each carton run including gaps."
)


def make(n, seed):
    rng = random.Random(seed)
    aisles = rng.sample("ABCDEF", 6)
    rows = []
    for run in range(n, 0, -1):
        # Each 24th slot admits two runs from successive aisles.
        slot = run - run // 25
        aisle = aisles[(run - 1) % 6]
        count = rng.randint(1, 5)
        lengths_cm = tuple(rng.choice((20, 30, 40, 60)) for _ in range(count))
        rows.append((slot, aisle, lengths_cm))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    lengths_cm = row[2]
    # Leave five centimetres between adjacent cartons.
    return sum(lengths_cm) + 5 * (len(lengths_cm) - 1)


def limit(n):
    return max(1, n // 2)
