from random import Random


TITLE = "Puppet show backdrop painting queue"
DESCRIPTION = (
    "The crew fills four easels with backdrop panels in order of their first "
    "rehearsal, then by longest combined painting and drying time. "
    "Sketch order breaks ties."
)


def make(n, seed):
    rng = Random(seed)
    scenes = ("Harbor", "Orchard", "Clock tower", "Pond", "Castle", "Market")
    # Each coat has an estimated drying time in minutes.
    coats = (("Wash", 15), ("Base coat", 45), ("Glaze", 30))
    rows = []
    while len(rows) < n:
        # The sketches for one backdrop arrive together.
        scene = rng.choice(scenes)
        rehearsal = rng.randint(1, 8)
        panels = min(n - len(rows), rng.randint(2, 5))
        for _ in range(panels):
            coat, drying = rng.choice(coats)
            painting = 5 * rng.randint(2, 9)
            ticket = len(rows) + 1
            rows.append((ticket, scene, rehearsal, coat, painting, drying))
    return tuple(rows)


def primary(row):
    return row[2]


def secondary(row):
    return -(row[4] + row[5])


def limit(n):
    return min(4, n)
