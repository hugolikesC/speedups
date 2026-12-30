import json
import random


TITLE = "Freight rail consignments by shipper and gross mass"
DESCRIPTION = (
    "A rail manifest dominated by one consolidator lists consignments by ascending "
    "shipper account and then by decreasing gross mass from each JSON waybill."
)


def make(n, seed):
    rng = random.Random(seed)
    account = rng.randrange(1000, 5000)
    serial = rng.randrange(1000000, 9000000)
    bulk = (3 * n + 4) // 5
    repeat = bulk + rng.randint(6, 12)
    rows = []
    for i in range(n):
        if i >= bulk:
            # Smaller shippers sometimes book a second consignment.
            if i == repeat:
                repeat += rng.randint(6, 12)
            else:
                account += rng.randint(1, 5)
        kg = rng.choice((250, 400, 500, 600, 750, 900, 1000))
        waybill = json.dumps({"pallets": rng.randint(1, 24), "kg_each": kg})
        rows.append((account, serial + i, waybill))

    # Neighboring records occasionally arrive out of account order.
    for start in range(bulk, n, 96):
        j = rng.randrange(start, min(n, start + 96))
        if rows[j][0] == rows[j - 1][0]:
            j -= 1
        rows[j - 1], rows[j] = rows[j], rows[j - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    waybill = json.loads(row[2])
    return -waybill["pallets"] * waybill["kg_each"]


def limit(n):
    return min(n, 64)
