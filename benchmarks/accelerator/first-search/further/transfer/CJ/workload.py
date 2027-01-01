"""Search imaginary drum shop listings for a buyer's short equipment names.

The list mixes generic names with requests for specific product series.
Some series and item combinations have been dropped from the shops' stock.
The shops also share a few popular items, so some names recur often.
"""

from random import Random


# Typical ticket prices in whole dollars for the fictional listings.
_GEAR = (
    ("kick", 290), ("snare", 135), ("rack tom", 86), ("floor tom", 142),
    ("ride", 195), ("crash", 118), ("splash", 65), ("hi-hat", 168),
    ("sticks", 14), ("brushes", 25), ("rods", 22), ("mallets", 32),
    ("throne", 105), ("pedal", 89), ("clutch", 18), ("beater", 17),
    ("clamp", 23), ("rim", 38), ("lug", 8), ("head", 24),
    ("drum key", 6), ("tom arm", 52), ("felt", 4), ("strap", 18),
    ("gong", 380), ("cowbell", 35), ("block", 28), ("shaker", 15),
    ("pad", 34), ("trigger", 59), ("mat", 49), ("stick bag", 31),
)
_CONDITION = (("new", 100), ("new", 100), ("demo", 85), ("used", 65))


def generate(seed, count, length, terms):
    rng = Random(seed)
    series = rng.sample("ABCDEFGHJKLMNPQRSTUVWXYZ", 12)
    catalog = [
        (f"{letter}{line} {part}", price)
        for letter in series
        for line in range(1, 6)
        for part, price in _GEAR
    ]
    rng.shuffle(catalog)
    missing = max(2, terms // 4)
    retired = catalog[:missing]
    stocked = catalog[missing:]
    popular = rng.sample(stocked, 12)

    files = []
    cursor = 0
    for shop in range(count):
        page = bytearray(f"Drum counter {shop + 1} | local inventory\n", "ascii")
        # Deal the shuffled catalog across stores. Only advance the cursor
        # for complete entries, so a cut-off item can appear on the next page.
        for row in range(length // 20 + 1):
            common = row % 5 == 4
            name, price = rng.choice(popular) if common else stocked[cursor % len(stocked)]
            condition, percent = rng.choice(_CONDITION)
            ticket = max(1, price * (percent + rng.randint(-4, 4)) // 100)
            units = rng.randint(1, 8) if condition == "new" else 1
            page.extend(f"{name} | {condition} | ${ticket} | {units} in stock\n".encode("ascii"))
            if not common and len(page) <= length:
                cursor += 1
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    generic = rng.sample(_GEAR, min(len(_GEAR), terms // 5))
    requests = generic + retired + stocked[:terms - len(generic) - missing]
    rng.shuffle(requests)
    words = tuple(name.encode("ascii") for name, _ in requests)
    return tuple(files), words
