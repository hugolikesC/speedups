import json
import random


TITLE = "3D print queue by filament and estimated duration"
DESCRIPTION = "A print farm groups jobs by filament code and runs shorter jobs first using the minutes in each slicer JSON report, preserving queue order on ties."
_MATERIALS = ("ABS", "ASA", "PA", "PETG", "PLA", "TPU")


def make(n, seed):
    rng = random.Random(seed)
    queues = [[] for _ in _MATERIALS]
    choices = rng.choices(range(len(queues)), weights=(2, 1, 1, 4, 8, 2), k=n)
    for ticket, index in enumerate(choices, 1):
        minutes = 5 * rng.randint(2, 48)
        report = json.dumps({"minutes": minutes, "grams": rng.randint(2, minutes)})
        queues[index].append((_MATERIALS[index], ticket, report))

    rows = []
    boundaries = []
    for queue in queues:
        if queue:
            if rows:
                boundaries.append(len(rows))
            rows.extend(queue)
    # Small queue edits occasionally move a job across a material change.
    for i in rng.sample(boundaries, min(3, n // 8, len(boundaries))):
        rows[i - 1], rows[i] = rows[i], rows[i - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["minutes"]


def limit(n):
    return None
