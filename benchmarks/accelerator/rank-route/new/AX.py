import random


TITLE = "Miniature railway packing sheet by case and padded footprint"
DESCRIPTION = (
    "A 24-line packing sheet lists miniature railway pieces by ascending "
    "transport case number, largest footprint first within each case. "
    "Footprints include foam on all four sides, and ties retain scan order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Model, length, width and foam margin per side in millimetres.
    stock = (("open wagon", 78, 32, 5), ("brake van", 85, 32, 5),
             ("coach", 245, 35, 6), ("locomotive", 162, 36, 8))
    scenery = (("signal box", 90, 65, 8), ("goods shed", 154, 96, 10),
               ("platform shelter", 110, 50, 6), ("station", 220, 90, 10))
    rows = []
    case_number = remaining = 0
    for serial in range(1, n + 1):
        if remaining == 0:
            case_number += 1
            if rng.randrange(3):
                models, remaining = stock, rng.randint(7, 12)
            else:
                models, remaining = scenery, rng.randint(4, 7)
        model, length, width, margin = rng.choice(models)
        rows.append((case_number, length, width, margin, model, f"R{serial:04d}"))
        remaining -= 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    padding = 2 * row[3]
    return -((row[1] + padding) * (row[2] + padding))


def limit(n):
    return min(n, 24)
