from random import Random


TITLE = "Industrial paint panel colour matching"
DESCRIPTION = "Paint test panels are ordered by colour code and then by squared distance from the master colour using three signed CIELAB offsets recorded in tenths."


def make(n, seed):
    rng = Random(seed)
    colours = max(1, n // 4)
    rows = []
    for i in range(n):
        code = f"PC-{1 + i % colours:04d}"
        reading = "|".join(f"{rng.randint(-6, 6):+d}" for _ in range(3))
        rows.append((code, i + 1, reading))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    lightness, a, b = map(int, row[2].split("|"))
    return lightness * lightness + a * a + b * b


def limit(n):
    return None
