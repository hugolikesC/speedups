import random


TITLE = "Paper mill cutting list by dispatch shift and trim area"
DESCRIPTION = (
    "The mill lists the next eight slitting jobs by earliest dispatch shift, "
    "then by least trim area, keeping intake order on ties. Each job cuts as "
    "many equal strips as fit across the usable roll and trims the remaining "
    "width along the full run."
)


def make(n, seed):
    rng = random.Random(seed)
    rolls = (2400, 2500, 2800, 3000, 3150, 3200)
    strips = (210, 240, 250, 280, 297, 315, 350, 375, 400, 420, 450, 500, 525, 560, 600)
    lengths = (600, 800, 1000, 1200, 1500, 2000)
    jobs = []
    for ticket in range(1, n + 1):
        shift = rng.randint(1, 18)
        roll_mm = rng.choice(rolls)
        strip_mm = rng.choice(strips)
        run_m = rng.choice(lengths)
        jobs.append((shift, roll_mm, strip_mm, run_m, f"SL-{ticket:05d}"))
    return tuple(jobs)


def primary(row):
    return row[0]


def secondary(row):
    return (row[1] % row[2]) * row[3]


def limit(n):
    return min(n, 8)
