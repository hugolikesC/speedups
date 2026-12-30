import json
import random


TITLE = "Daily two-way traffic totals by counter district"
DESCRIPTION = (
    "Daily traffic reports sort by district name and then by increasing total "
    "vehicle count across both directions in each JSON record, preserving arrival order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # A dense central network and smaller districts share one reporting queue.
    districts = ["Central"] * 48 + ["North"] * 11 + ["West"] * 4 + ["Harbor"]
    rng.shuffle(districts)
    typical = [rng.randint(500, 22000) for _ in districts]
    rows = []
    for i in range(n):
        day, site = divmod(i, len(districts))
        base = typical[site]
        spread = base // 5
        inbound = rng.randint(base - spread, base + spread)
        outbound = rng.randint(base - spread, base + spread)
        counts = json.dumps({"in": inbound, "out": outbound})
        rows.append((districts[site], site + 1, day + 1, counts))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    counts = json.loads(row[3])
    return counts["in"] + counts["out"]


def limit(n):
    return None
