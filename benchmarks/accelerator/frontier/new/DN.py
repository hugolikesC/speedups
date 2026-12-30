import random


TITLE = "Gemstone mount fitting tray for a new exhibit"
DESCRIPTION = (
    "Fill a 24-slot tray with gemstones for mount fitting. "
    "Visit display cases in installation order, taking wider stones first "
    "within each case and keeping intake order for equal widths."
)


def make(n, seed):
    rng = random.Random(seed)
    cases = max(3, (n + 19) // 20)
    stones = ("Amethyst", "Citrine", "Garnet", "Peridot", "Spinel", "Topaz")
    shapes = ("Round", "Oval", "Pear", "Cushion", "Octagon")
    widths = (30, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100, 120, 140)

    # Case number, width in tenths of a millimetre, stone, shape, inventory tag.
    return tuple(
        (rng.randint(1, cases), rng.choice(widths), rng.choice(stones),
         rng.choice(shapes), f"G-{number:05d}")
        for number in range(1, n + 1)
    )


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return min(n, 24)
