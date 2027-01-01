"""Search fixed-size excerpts from a pottery shop's shelf inventory.

Buyers look up product names and specific glaze variants. The list includes
two labels from the first shelf and variants outside a collection's palette.
Quantities and packing notes vary between shelves.
"""

from random import Random


COLLECTIONS = (
    "Bramble", "Clifftop", "Dune", "Fernbank", "Lakeside",
    "Marsh", "Orchard", "Pebble", "Saltbox", "Tideline",
)
PRODUCTS = (
    "breakfast mug", "espresso cup", "tea bowl", "cereal bowl", "pasta bowl",
    "side plate", "dinner plate", "oval platter", "milk jug", "sugar pot",
    "butter dish", "teapot",
)
GLAZES = (
    "chalk white", "sea green", "iron blue", "oatmeal", "burnt orange",
    "charcoal", "speckled cream", "moss green",
)
NOTES = (
    "Boxed sets", "Wrapped individually", "Display stock included",
    "Reserve stock only", "Ready for dispatch",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    names, stocked, unavailable = [], [], []
    for collection in COLLECTIONS:
        palette = rng.sample(GLAZES, len(GLAZES))
        for product in PRODUCTS:
            name = f"{collection} {product}"
            names.append(name)
            stocked.extend(f"{name} in {glaze}" for glaze in palette[:5])
            unavailable.extend(f"{name} in {glaze}" for glaze in palette[5:])

    rng.shuffle(stocked)
    missing = max(2, terms // 4)
    general = min(terms // 4, terms - missing - 2, len(names))
    variants = terms - missing - general
    requests = stocked[:2] + rng.sample(stocked[2:], variants - 2)
    requests.extend(rng.sample(names, general))
    requests.extend(rng.sample(unavailable, missing))
    rng.shuffle(requests)

    files = []
    position = 0
    for shelf in range(count):
        page = bytearray(f"Shelf {shelf + 1:04d} | Stoneware inventory\n", "ascii")
        for _ in range(length):
            if position == len(stocked):
                rng.shuffle(stocked)
                position = 0
            label = stocked[position]
            position += 1
            units = rng.choice((1, 2, 4, 6))
            packs = rng.randint(1, 24)
            row = f"{label}. Pack size {units}. Packs on hand {packs}. {rng.choice(NOTES)}.\n"
            page.extend(row.encode("ascii"))
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    return tuple(files), tuple(query.encode("ascii") for query in requests)
