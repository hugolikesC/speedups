"""Fixed-size excerpts from daily ceramic kiln unloading logs.

A stock audit looks for firing dates, kilns, glazes and specific products.
Some searches combine a product with its finish. Recorded trays supply hits.
The next month's schedule, an idle kiln and retired product codes supply misses.
"""

from random import Random


_GLAZES = (
    "Copper Green", "Pale Celadon", "Iron Celadon", "Honey Amber",
    "Blue Ash", "Pearl Ash", "Cobalt Blue", "Shino", "Tenmoku",
    "Oat White", "Salt White", "Satin Black", "Moss", "Speckled Moss",
    "Rust Red", "Sea Glass", "Midnight Blue", "Warm Sand",
)
_FORMS = ("MUG", "JUG", "BOWL", "DISH", "CUP", "PLATE", "VASE", "POT")


def _product(number):
    return f"{_FORMS[number % len(_FORMS)]}-{number:04d}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    month = rng.randint(1, 11)
    fleet = rng.sample(range(1, 13), 7)
    catalog = rng.sample(range(1000, 10000), 2048)
    active = tuple(_product(n) for n in catalog[:512])
    files = []
    dates, kilns, glazes, products, pairs = {}, {}, {}, {}, {}

    # Six kilns fire each day. Each load uses five glazes.
    for run in range(count):
        day, station = divmod(run, 6)
        date = f"2026-{month:02d}-{day + 1:02d}"
        kiln = f"kiln=K{fleet[station]:02d}"
        dates[date] = kilns[kiln] = None
        log = bytearray(f"{date} {kiln} unload report\n", "ascii")
        finishes = rng.sample(_GLAZES, 5)
        for tray in range(1, length + 1):
            code = rng.choice(active)
            glaze = rng.choice(finishes)
            pair = f"{code} glaze={glaze}"
            pieces = rng.randint(4, 24)
            rejects = rng.choice((0, 0, 0, 0, 1, 2))
            line = f"tray={tray:03d} {pair} pieces={pieces} rejects={rejects}\n"
            log.extend(line.encode("ascii"))
            if len(log) <= length:
                glazes[glaze] = products[code] = pairs[pair] = None
            if len(log) >= length:
                break
        files.append(bytes(log[:length]))

    # Sample each field, then look for particular product and finish pairs.
    # Query count has no effect on the catalog or reports.
    queries = []
    for values, divisor in ((dates, 16), (kilns, 16), (glazes, 8), (products, 4)):
        queries.extend(rng.sample(tuple(values), min(len(values), terms // divisor)))
    specific = min(len(pairs), 2 * terms // 3 - len(queries))
    queries.extend(rng.sample(tuple(pairs), specific))
    queries.append(f"kiln=K{fleet[-1]:02d}")
    queries.append(f"2026-{month + 1:02d}-{rng.randint(1, 28):02d}")
    for number in rng.sample(catalog[512:], terms - len(queries)):
        code = _product(number)
        if rng.randrange(2):
            code += f" glaze={rng.choice(_GLAZES)}"
        queries.append(code)
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
