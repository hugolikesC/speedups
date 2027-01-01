"""Find print jobs affected by revisions to a studio's colour palette.

Each job lists page elements, named tints and four ink percentages in CMYK
order. Searches range from short ink pairs to complete swatch instructions.
The review also looks for older mixes with more black and for specialty
inks that the four-colour jobs never use.
"""

from random import Random


COLOURS = (
    ("Lake", 86, 39, 14, 4), ("Iris", 58, 77, 8, 2),
    ("Fern", 72, 18, 87, 9), ("Pear", 31, 5, 83, 1),
    ("Slate", 48, 37, 28, 45), ("Ink", 52, 39, 43, 75),
    ("Orchid", 24, 71, 11, 3), ("Plum", 44, 88, 31, 23),
    ("Lagoon", 78, 7, 36, 1), ("Moss", 45, 29, 75, 22),
    ("Wheat", 5, 19, 64, 1), ("Ochre", 12, 42, 96, 6),
    ("Brick", 14, 82, 83, 14), ("Peach", 3, 38, 43, 1),
    ("Rust", 21, 62, 91, 17), ("Cherry", 6, 94, 58, 5),
)
ELEMENTS = ("Field", "Heading", "Border", "Caption", "Icon", "Rule")


def _palette(rng):
    swatches, fragments = [], []
    for name, *recipe in COLOURS:
        press = [value + rng.randint(-1, 2) for value in recipe]
        fragments.append(name)
        for tint in range(5, 101, 5):
            c, m, y, k = ((value * tint + 50) // 100 for value in press)
            label = f"{name} {tint}%"
            pair = f"C{c:03} M{m:03}"
            mix = f"{pair} Y{y:03} K{k:03}"
            current = f"{label} [{mix}]"
            earlier = f"{label} [{pair} Y{y:03} K{k + 2:03}]"
            swatches.append(current)
            fragments.extend((label, pair, mix, f"{label} [{pair}", current, earlier))
    return swatches, list(dict.fromkeys(fragments))


def _line(text):
    return (text.ljust(63) + "\n").encode("ascii")


def generate(seed, count, length, terms):
    rng = Random(seed)
    swatches, fragments = _palette(rng)
    files = []
    queries = ["Metallic Gold", "Fluorescent Pink"]
    for job in range(count):
        inks = rng.sample(swatches, len(ELEMENTS))
        if job == 0:
            queries.extend(inks[:2])
        title = f"Print job {job + 1:04} | CMYK separations | Tint and ink coverage"
        sheet = bytearray(_line(title))
        for index in range((length + 63) // 64 - 1):
            page, element = divmod(index, len(ELEMENTS))
            if page and element == 0:
                rng.shuffle(inks)
            role = ELEMENTS[element]
            mode = "Overprint" if role in ("Caption", "Rule") else "Knockout"
            sheet.extend(_line(f"P{page + 1:03} {role:<8} {inks[element]} {mode}"))
        files.append(bytes(sheet[:length]))

    queries.extend(rng.sample(fragments, terms - len(queries)))
    rng.shuffle(queries)
    return tuple(files), tuple(text.encode("ascii") for text in queries)
