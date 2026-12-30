"""Stock lots of flexible plumbing connectors."""

from random import Random


TITLE = "Flexible plumbing connectors by size and end fitting"
DESCRIPTION = "Stock lots sort by a fixed-width bore and length code in millimetres, then by fitting name with case, outer spaces and hyphens normalized."

_BORES = (6, 8, 10, 12, 15, 16, 18, 20, 22, 25, 28, 32, 35, 38, 40, 50)
_FITTINGS = ("Push Fit", " PUSH-FIT ", "compression", "Compression ",
             "Female Thread", "female-thread", "Male Thread", " MALE-THREAD")


def make(n, seed):
    rng = Random(seed)
    rows = []
    # Each bore comes in 128 lengths at 25 mm intervals.
    for code in rng.sample(range(len(_BORES) * 128), (n + 3) // 4):
        step, bore = divmod(code, len(_BORES))
        size = f"{_BORES[bore]:02d}x{150 + 25 * step:04d}"
        for _ in range(min(4, n - len(rows))):
            lot = f"L{len(rows) + 1:05d}"
            rows.append((size, rng.choice(_FITTINGS), lot, rng.randint(1, 48)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1].strip().casefold().replace("-", " ")


def limit(n):
    return None
