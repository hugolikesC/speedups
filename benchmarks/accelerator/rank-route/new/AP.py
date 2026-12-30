import random


TITLE = "Flower show ribbon print queue by pickup time and roll color"
DESCRIPTION = (
    "Flower show judges submit ribbon orders one class at a time. "
    "The print desk fills a tray of up to 24 ribbons by earliest pickup time, "
    "then alphabetically by roll color to reduce roll changes, keeping submission order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    classes = list(range(1, (n + 2) // 3 + 1))
    rng.shuffle(classes)
    awards = (("Blue", "First"), ("Red", "Second"), ("White", "Third"))
    jobs = []
    for number in classes:
        # Half-hour pickup slots from 10 am to 5 pm in minutes after midnight.
        pickup = rng.randrange(20, 35) * 30
        for color, place in awards:
            if len(jobs) == n:
                break
            jobs.append((pickup, color, f"Class {number:04d} - {place}"))
    return tuple(jobs)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(24, n)
