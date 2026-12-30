import random


TITLE = "Single-hall motor show booth directory"
DESCRIPTION = (
    "A shuffled list of vehicle exhibits from one hall is sorted by hall name "
    "and booth number, preserving arrival order within each shared booth."
)


def make(n, seed):
    rng = random.Random(seed)
    hall = rng.choice(("North Hall", "East Hall", "South Hall", "West Hall"))
    styles = ("coupe", "sedan", "wagon", "roadster", "hatchback", "pickup")
    rows = []
    booth = 101
    while len(rows) < n:
        count = min(n - len(rows), rng.randint(2, 5))
        for style in rng.sample(styles, count):
            exhibit_id = len(rows) + 1
            rows.append((hall, booth, style, exhibit_id))
        booth += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
