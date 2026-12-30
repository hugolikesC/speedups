import json
import random


TITLE = "Retail returns by ticket and receipt line"
DESCRIPTION = "The returns desk sorts shuffled unit scans by increasing ticket number, then by the original receipt line stored in each scan's JSON record."


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(100000, 900000)
    extra = n // 16
    tickets = list(range(first, first + n - extra))
    # A second unit can come from the same receipt line or a different one.
    tickets.extend(rng.sample(tickets, extra))
    rows = []
    for scan, ticket in enumerate(tickets, 1):
        record = json.dumps({
            "receipt_line": rng.randint(1, 12),
            "condition": rng.choice(("sealed", "opened", "damaged")),
        })
        rows.append((ticket, scan, record))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[2])["receipt_line"]


def limit(n):
    return None
