import json
import random


TITLE = "Paper mill reel scanner logs"
DESCRIPTION = (
    "Shuffled gauge readings from a single paper reel are ordered by reel ID "
    "and then by scan number from the JSON payload, preserving input order within each scan."
)


def make(n, seed):
    rng = random.Random(seed)
    reel = f"PM{rng.randint(1, 4)}-R{rng.randint(10000, 99999)}"
    gauges = (("basis_weight_gsm", 80), ("thickness_um", 104), ("brightness_pct", 91))
    rows = []
    for i in range(n):
        scan, channel = divmod(i, len(gauges))
        tag, nominal = gauges[channel]
        payload = json.dumps({"scan": scan + 1, "reading": nominal + rng.randint(-2, 2)})
        rows.append((reel, tag, payload))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["scan"]


def limit(n):
    return None
