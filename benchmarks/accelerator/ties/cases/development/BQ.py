"""Stock rotation for a pottery studio."""

import json
import random


TITLE = "Ceramic glaze batches by remaining mass"
DESCRIPTION = (
    "The studio sorts batches by glaze recipe and then by increasing net glaze mass "
    "from scale records, with one recipe in each shuffled inventory."
)


def make(n, seed):
    rng = random.Random(seed)
    recipe = rng.choice(("Lagoon satin", "Sand matte", "Cloud gloss"))
    rows = []
    for batch in range(1, n + 1):
        tare = rng.choice((160, 210, 275, 360))
        gross = tare + 25 * rng.randint(1, 40)
        ticket = json.dumps({"gross_g": gross, "tare_g": tare})
        rows.append((recipe, f"B{batch:04d}", ticket))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    ticket = json.loads(row[2])
    return ticket["gross_g"] - ticket["tare_g"]


def limit(n):
    return None
