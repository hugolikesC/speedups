from random import Random


TITLE = "Help articles by weekly readership in one section"
DESCRIPTION = (
    "The help center groups articles by section and ranks them by descending "
    "total views over seven days, preserving the shuffled export order on ties."
)


def make(n, seed):
    rng = Random(seed)
    rows = []
    for article_id in range(1, n + 1):
        typical = rng.choice((1, 2, 4, 8, 16, 32, 64))
        weekdays = tuple(rng.randint(0, 2 * typical) for _ in range(5))
        weekend = tuple(rng.randint(0, typical) for _ in range(2))
        rows.append(("Troubleshooting", article_id, weekdays + weekend))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -sum(row[2])


def limit(n):
    return None
