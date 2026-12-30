import random


TITLE = "Gallery artworks by exhibition slot and frame width"
DESCRIPTION = (
    "The gallery sorts a shuffled intake list of paired artworks by exhibition "
    "slot code, then by increasing frame width in centimetres, preserving "
    "intake order for equal widths within a slot."
)


def make(n, seed):
    rng = random.Random(seed)
    widths = (30, 40, 50, 60, 70, 80)
    rows = []
    for i in range(n):
        room, bay = divmod(i // 2, 24)
        slot = f"R{room + 1:03d}-B{bay + 1:02d}"
        rows.append((slot, rng.choice(widths), f"ART-{i + 1:05d}"))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
