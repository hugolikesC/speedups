import random


TITLE = "Offline map tile inventory by zoom sheet and row"
DESCRIPTION = (
    "Shuffled cache entries sort by zoom-prefixed sheet ID and then by tile row "
    "from north to south, preserving import order within each row."
)


def make(n, seed):
    rng = random.Random(seed)
    sheet_number = rng.randrange(1 << 24)
    rows = []
    while len(rows) < n:
        # Each cache sheet covers an eight by eight square of map tiles.
        zoom = rng.randint(8, 15)
        across = 1 << (zoom - 3)
        sy, sx = divmod(sheet_number % (across * across), across)
        sheet = f"Z{zoom:02d}-Y{sy:04d}-X{sx:04d}"
        sheet_number += 1

        left = n - len(rows)
        count = min(rng.randint(16, 64), left - 16) if left >= 32 else left
        for cell in rng.sample(range(64), count):
            dy, dx = divmod(cell, 8)
            size_bytes = rng.randint(512, 65536)
            rows.append((sheet, 8 * sx + dx, 8 * sy + dy, size_bytes))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[2]


def limit(n):
    return None
