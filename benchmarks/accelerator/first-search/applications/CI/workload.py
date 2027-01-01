"""Search paint shipment manifests using fragments of printed batch labels.

A label joins a shade, a six-digit lot number and a finish. A colour such
as BLUE appears inside SKYBLUE, and a copied lot number can include parts
of the surrounding text. The search list also covers lots held back at
the factory. Their numbers never appear in the shipment records.
"""

from random import Random


_SHADES = (
    ("SKY", "BLUE"), ("MOSS", "GREEN"), ("BRICK", "RED"),
    ("ROSE", "PINK"), ("CHALK", "WHITE"), ("JET", "BLACK"),
    ("SUN", "YELLOW"), ("STONE", "GREY"), ("BURNT", "ORANGE"),
    ("COCOA", "BROWN"), ("ROYAL", "PURPLE"), ("ANTIQUE", "GOLD"),
)
_FINISHES = ("MATTE", "SATIN", "GLOSS", "EGGSHELL")
_ROW = "{:<26}  {:03d} x {:02d}L\n"


def generate(seed, count, length, terms):
    rng = Random(seed)
    shades = list(_SHADES)
    rng.shuffle(shades)
    rows = length // len(_ROW.format("", 1, 1))
    shipped = min(count * rows, max(count, 2 * terms))
    common = min(terms // 4, len(shades), shipped)
    held = max(2, terms // 3, terms - common - shipped)
    numbers = rng.sample(range(100000, 1000000), shipped + held)
    batches = []
    for i, number in enumerate(numbers):
        tone, colour = shades[i % len(shades)]
        batches.append((tone, colour, str(number), rng.choice(_FINISHES)))

    # Give each manifest a distinct opening lot. Distribute every shipped
    # lot once, then draw further packs from the same stock.
    labels = ["".join(batch) for batch in batches[:shipped]]
    files = []
    for manifest in range(count):
        lines = []
        for row in range(rows):
            index = manifest + row * count
            label = labels[index] if index < shipped else rng.choice(labels)
            litres = rng.choice((1, 2, 5, 10, 20))
            lines.append(_ROW.format(label, rng.randint(1, 48), litres))
        files.append("".join(lines).ljust(length).encode("ascii"))

    words = [colour.encode("ascii") for _, colour in shades[:common]]
    selected = rng.sample(range(shipped), terms - common - held)
    selected.extend(range(shipped, shipped + held))
    # Keep a few complete labels among the partial transcriptions.
    for position, i in enumerate(selected, 1):
        tone, colour, lot, finish = batches[i]
        if position % 6 == 0:
            fragment = tone + colour + lot + finish
        else:
            fragment = rng.choice((
                lot, colour + lot, lot + finish, colour[-2:] + lot + finish[:1],
                colour + lot + finish,
            ))
        words.append(fragment.encode("ascii"))
    rng.shuffle(words)
    return tuple(files), tuple(words)
