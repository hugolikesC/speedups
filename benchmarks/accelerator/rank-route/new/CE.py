import random


TITLE = "First sheet of herb labels in display order"
DESCRIPTION = (
    "Fill a sheet of up to 24 labels in display number order, then alphabetically "
    "by herb name within each display, ignoring capitalization. Pack sizes for "
    "the same herb on a display keep their request order."
)


def make(n, seed):
    rng = random.Random(seed)
    herbs = (
        "Basil", "Chives", "Dill", "Lemon balm", "Mint", "Oregano",
        "Parsley", "Rosemary", "Sage", "Tarragon", "Thyme",
    )
    displays = max(1, (n + 11) // 12)
    requests = []
    for ticket in range(1, n + 1):
        display = rng.randint(1, displays)
        name = rng.choice(herbs)
        if rng.randrange(3) == 0:
            name = name.upper()
        pack = rng.choice(("15 g", "30 g", "60 g"))
        requests.append((display, name, pack, f"TAG-{ticket:04d}"))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return row[1].casefold()


def limit(n):
    return min(n, 24)
