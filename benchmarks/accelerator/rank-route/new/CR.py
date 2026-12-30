import random


TITLE = "Chandlery rope offcuts by diameter and price per metre"
DESCRIPTION = (
    "The chandlery prints a display tag for every offcut, ordered by increasing "
    "rope diameter and then by price per metre rounded to the nearest cent. "
    "Half cents round up and tied tags stay in intake order."
)


def make(n, seed):
    rng = random.Random(seed)
    diameters = (4, 6, 6, 8, 8, 10, 10, 12, 12, 14, 16, 18, 20)
    materials = (("Polypropylene", 1), ("Nylon", 2), ("Braided polyester", 3))
    colours = ("White", "Blue", "Black", "Red", "Yellow")
    rows = []
    for number in range(1, n + 1):
        diameter_mm = rng.choice(diameters)
        material, factor = rng.choice(materials)
        length_cm = rng.randrange(100, 1501, 50)
        rate = 20 + factor * diameter_mm ** 2
        # Round the whole piece's ticket price to the nearest 25 cents.
        cents = 25 * ((rate * length_cm + 1250) // 2500)
        rows.append((diameter_mm, length_cm, cents, material,
                     rng.choice(colours), f"R{number:04d}"))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    length_cm, cents = row[1], row[2]
    return (100 * cents + length_cm // 2) // length_cm


def limit(n):
    return None
