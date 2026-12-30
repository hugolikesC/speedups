import random


TITLE = "Puzzle swap assembly by set and flat edges"
DESCRIPTION = (
    "Volunteers sort all loose pieces by the set code printed on the back. "
    "Within each set they start with corners, then place the other border "
    "pieces and finally the interior pieces, keeping scan order within each group."
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    box = rng.randrange(1000, 8000)
    while len(rows) < n:
        code = f"Set-{box:04d}"
        width, height = rng.choice(((10, 10), (20, 15), (25, 20)))
        loose = min(n - len(rows), rng.randint(6, 36))
        for position in rng.sample(range(width * height), loose):
            y, x = divmod(position, width)
            # The scan records one bit per flat edge, clockwise from the top.
            edges = ((y == 0) | ((x == width - 1) << 1)
                     | ((y == height - 1) << 2) | ((x == 0) << 3))
            rows.append((code, edges, f"Photo-{len(rows) + 1:04d}"))
        box += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return 2 - row[1].bit_count()


def limit(n):
    return None
