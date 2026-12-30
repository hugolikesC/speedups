import json
import random


TITLE = "Warehouse bin adjustments by product and unit change"
DESCRIPTION = (
    "Shuffled warehouse bins sort by product code and then by counted units "
    "minus expected units from each JSON report, placing shortages first."
)


def make(n, seed):
    rng = random.Random(seed)
    products = max(1, n // 4)
    rows = []
    for i in range(n):
        bin_index, product = divmod(i, products)
        expected = rng.randint(5, 80)
        counted = expected + rng.randrange(4) - rng.randrange(4)
        report = json.dumps({"expected": expected, "counted": counted})
        rows.append((f"SKU-{product + 1:04d}", bin_index + 1, report))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    report = json.loads(row[2])
    return report["counted"] - report["expected"]


def limit(n):
    return max(1, n // 2)
