import random


TITLE = "Cabinet rail cuts at one saw setting"
DESCRIPTION = (
    "A cabinet shop sorts shuffled requests for equal-length rails by cut length "
    "in millimetres and then by assembly label after case folding and whitespace normalization."
)


def make(n, seed):
    rng = random.Random(seed)
    # All rails in the batch fit between two 18 mm side panels.
    length_mm = rng.choice((400, 450, 500, 600, 800, 900)) - 2 * 18
    cabinets = ("Base cabinet", "Wall cabinet", "Tall cabinet", "Island unit", "Vanity unit")
    rails = ("front rail", "back rail", "upper rail", "lower rail")
    rows = []
    for ticket in range(1, n + 1):
        label = rng.choice(cabinets) + rng.choice((" ", "  ", "   ")) + rng.choice(rails)
        if rng.randrange(2):
            label = label.upper()
        quantity = rng.randint(1, 8)
        rows.append((length_mm, label, ticket, quantity))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return max(1, n // 10)
