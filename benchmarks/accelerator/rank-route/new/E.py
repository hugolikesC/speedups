import random


TITLE = "Weaving studio swatches for a slate blue sample board"
DESCRIPTION = (
    "Choose up to six woven swatches by increasing squared CIELAB distance "
    "from the slate blue target (42, -8, -17). At equal distances, prefer "
    "the lower quoted price in cents per metre."
)


def make(n, seed):
    rng = random.Random(seed)
    shades = ((35, 1, -22), (45, -9, -15), (41, -4, -12),
              (50, -15, -9), (38, -7, -19), (53, -5, -16))
    fibres = (("cotton", 1450), ("linen", 2400), ("wool", 2800))
    weaves = (("plain", 0), ("twill", 150), ("basket", 100), ("herringbone", 350))
    rows = []
    for i in range(n):
        # Each sample card holds four weave trials on the same warp.
        card, slot = divmod(i, len(weaves))
        if slot == 0:
            light, a, b = rng.choice(shades)
            fibre, base = rng.choice(fibres)
        weave, extra = weaves[slot]
        locator = f"Card {card + 1:04d}-{slot + 1}"
        rows.append((light + rng.randint(-4, 4), a + rng.randint(-3, 3),
                     b + rng.randint(-3, 3), base + extra, fibre, weave, locator))
    return tuple(rows)


def primary(row):
    dl, da, db = row[0] - 42, row[1] + 8, row[2] + 17
    return dl * dl + da * da + db * db


def secondary(row):
    return row[3]


def limit(n):
    return min(n, 6)
