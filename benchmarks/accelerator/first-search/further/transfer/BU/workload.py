"""Search assembly sheets for fasteners during a conveyor parts review.

A fitter records both a stock code and a description for each step. Each
sheet starts with its own kit, then repeats parts from that kit and from
common stock. Reviewers look for codes and descriptions of fitted parts
alongside similar alternatives that stayed in the stockroom.
"""

from random import Random


_SIZES = (
    (4, (8, 10, 12, 16, 20, 25, 30, 35)),
    (5, (10, 12, 16, 20, 25, 30, 35, 40)),
    (6, (12, 16, 20, 25, 30, 35, 40, 45)),
    (8, (16, 20, 25, 30, 35, 40, 45, 50)),
    (10, (20, 25, 30, 35, 40, 45, 50, 60)),
    (12, (25, 30, 35, 40, 45, 50, 60, 70)),
)
_HEADS = (
    ("HB", "hex head bolt"),
    ("FB", "flange bolt"),
    ("SC", "socket head cap screw"),
    ("BS", "button head screw"),
)
_FINISHES = (("ZN", "zinc plated"), ("BO", "black oxide"), ("SS", "stainless"))
_MOUNTS = ("motor plate", "belt guide", "idler bracket", "roller frame",
           "shaft cover", "sensor rail", "tension arm", "inspection panel")


def generate(seed, count, length, terms):
    rng = Random(seed)
    stock = [
        (f"{code}-{diameter:02d}-{size:03d}-{grade}",
         f"M{diameter} x {size} mm {finish} {head}")
        for diameter, lengths in _SIZES
        for size in lengths
        for code, head in _HEADS
        for grade, finish in _FINISHES
    ]
    rng.shuffle(stock)
    # Deal eight parts per sheet, cycling through issued kits on larger jobs.
    issued = min(count * 8, len(stock) * 2 // 3)
    common = stock[:3]
    files = []
    for sheet in range(count):
        kit = [stock[(8 * sheet + j) % issued] for j in range(8)]
        rng.shuffle(kit)
        pool = kit + common
        doc = bytearray(f"Conveyor assembly sheet {sheet + 1:04d}\n", "ascii")
        for step in range(length // 40 + 1):
            code, name = kit[step] if step < len(kit) else rng.choice(pool)
            mount = rng.choice(_MOUNTS)
            qty = rng.choice((2, 4, 4, 6, 8))
            line = f"{step + 1:03d} | {mount} | Fit {qty} of {code} ({name}).\n"
            doc.extend(line.encode("ascii"))
            if len(doc) >= length:
                break
        files.append(bytes(doc[:length]))

    fitted = [field for part in stock[:issued] for field in part]
    spares = [field for part in stock[issued:] for field in part]
    hits = min(len(fitted), terms * 2 // 3)
    queries = rng.sample(fitted, hits) + rng.sample(spares, terms - hits)
    rng.shuffle(queries)
    return tuple(files), tuple(query.encode("ascii") for query in queries)
