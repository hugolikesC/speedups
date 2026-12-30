import random


TITLE = "Vintage computer museum photo loop by release year"
DESCRIPTION = (
    "The gallery screen cycles through all exhibit photos by computer release "
    "year and then by model name. Photos of the same model retain their "
    "curated sequence."
)


def make(n, seed):
    rng = random.Random(seed)
    families = ("Amberleaf", "Cedarwing", "Ferncrest", "Larkbyte", "Slatefin")
    views = ("Full system", "Keyboard", "Rear panel", "Inside the case")
    rows = []
    exhibit = 0
    while len(rows) < n:
        exhibit += 1
        year = rng.randrange(1976, 2000)
        model = f"{rng.choice(families)} {rng.choice('ACMX')}{year % 100:02d}"
        count = min(n - len(rows), rng.randint(1, len(views)))
        for view in views[:count]:
            rows.append((year, model, exhibit, view))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
