import random


TITLE = "Spur gears by pitch diameter for a mechanical exhibit"
DESCRIPTION = (
    "Arrange all the gears on a comparison rail by increasing pitch diameter, "
    "calculated by multiplying the gear module by the tooth count. "
    "For equal diameters, show fewer teeth first and keep matching gears "
    "in inventory order."
)


def make(n, seed):
    rng = random.Random(seed)
    lot = rng.randrange(1000, 10000)
    modules_tenths_mm = (10, 15, 20, 25, 30)
    tooth_counts = (18, 20, 24, 28, 30, 32, 36, 40, 48, 50, 60, 64, 72, 80)
    colours = ("blue", "yellow", "red", "white")
    return tuple(
        (rng.choice(modules_tenths_mm), rng.choice(tooth_counts),
         rng.choice(colours), f"G{lot}-{i + 1:04d}")
        for i in range(n)
    )


def primary(row):
    return row[0] * row[1]


def secondary(row):
    return row[1]


def limit(n):
    return None
