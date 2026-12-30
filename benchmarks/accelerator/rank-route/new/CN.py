import random


TITLE = "Amateur sky survey photo catalogue contact sheet"
DESCRIPTION = (
    "An amateur survey fills a 24-photo contact sheet from exposures of one "
    "field taken with the same filter and exposure length. Narrower star "
    "images come first, with lower sky background breaking ties and capture "
    "order preserved for equal readings."
)


def make(n, seed):
    """Return star width in tenths of a pixel, median sky level and file name."""
    rng = random.Random(seed)
    photos = []
    visit = remaining = 0
    for frame in range(1, n + 1):
        if remaining == 0:
            # Frames from one observing visit share similar sky conditions.
            visit += 1
            remaining = rng.randint(18, 54)
            width = rng.randint(21, 39)
            sky = rng.randint(450, 1250)
        measured_width = width + rng.randint(-2, 3)
        background = sky + rng.randint(-12, 12)
        name = f"visit{visit:03d}_frame{frame:04d}.fits"
        photos.append((measured_width, background, name))
        remaining -= 1
    return tuple(photos)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 24)
