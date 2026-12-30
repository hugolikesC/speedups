"""Select exhibits for the museum conservation workshop's next review."""

import random


TITLE = "Museum conservation queue by condition and start deadline"
DESCRIPTION = (
    "A museum shortlists up to eight exhibits for conservation, most urgent "
    "condition grade first. Within each grade, earlier start deadlines "
    "come first, with intake order preserved on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Six gallery installations share the workshop's working-day calendar.
    installations = tuple(4 + 10 * i + rng.randrange(5) for i in range(6))
    objects = (("print", 3), ("vase", 5), ("textile", 8), ("painted panel", 10))
    rows = []
    for number in range(1, n + 1):
        # Grade 1 is urgent, 2 needs repair and 3 is routine preparation.
        grade = rng.choice((1, 2, 2, 2, 3, 3, 3, 3, 3, 3))
        kind, max_days = rng.choice(objects)
        install = rng.choice(installations)
        workdays = rng.randint(1, max_days)
        rows.append((grade, install, workdays, kind, f"EX-{number:04d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1] - row[2]


def limit(n):
    return min(n, 8)
