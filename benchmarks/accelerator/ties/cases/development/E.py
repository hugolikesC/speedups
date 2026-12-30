import json
import random


TITLE = "Machine part offers by stock code and dispatch time"
DESCRIPTION = (
    "A shuffled machine parts catalogue ranks offers by ascending stock code "
    "and then by the shortest dispatch time recorded in each supplier's JSON data."
)


def make(n, seed):
    rng = random.Random(seed)
    parts = (("CP", "Coupling"), ("GP", "Guide pulley"), ("SC", "Shaft collar"),
             ("SG", "Spur gear"), ("TR", "Track roller"))
    extra = n // 40
    offers = []
    for i in range(n - extra):
        prefix, name = rng.choice(parts)
        offers.append((f"{prefix}-{10000 + i}", name, rng.randint(1, 12)))

    # A few parts have a second supplier. Skip the original supplier number.
    for code, name, supplier in rng.sample(offers, extra):
        other = rng.randint(1, 11)
        if other >= supplier:
            other += 1
        offers.append((code, name, other))

    rng.shuffle(offers)
    rows = []
    for code, name, supplier in offers:
        details = json.dumps({"dispatch_days": rng.randint(0, 14),
                              "pack_size": rng.choice((1, 2, 5, 10))})
        rows.append((code, name, supplier, details))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return json.loads(row[3])["dispatch_days"]


def limit(n):
    return 1
