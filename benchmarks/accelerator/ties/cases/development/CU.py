import random


TITLE = "Garden watering plan by due day and bed name"
DESCRIPTION = (
    "Shuffled valve runs, mostly due today, are ordered by days until watering "
    "and then by case-folded bed name with whitespace collapsed."
)


def make(n, seed):
    rng = random.Random(seed)
    areas = ("East Terrace", "Orchard Walk", "North Lawn", "Rose Court", "Lower Path")
    rows = []
    bed = 0
    while len(rows) < n:
        bed += 1
        day = rng.choices(range(7), cum_weights=(66, 82, 90, 94, 97, 99, 100))[0]
        name = f"{rng.choice(areas)} Bed {bed:04d}"
        label = name if rng.randrange(3) else name.lower().replace(" ", "  ")
        # Each run records the due day, bed label, local valve and minutes.
        rows.append((day, label, "A", rng.randint(5, 25)))
        if len(rows) < n and rng.randrange(9) == 0:
            second_label = " " + name.upper().replace(" ", "   ") + " "
            rows.append((day, second_label, "B", rng.randint(5, 25)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return min(n, 64)
