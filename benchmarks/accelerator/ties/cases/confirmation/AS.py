from random import Random


TITLE = "Art fair stall directory by zone and display name"
DESCRIPTION = (
    "Stalls in the central hall and satellite venues are listed by zone number, "
    "then by display name after case folding and whitespace normalization."
)

_COLORS = ("Amber", "Azure", "Cobalt", "Copper", "Crimson", "Gold", "Indigo",
           "Ivory", "Ochre", "Ruby", "Silver", "Slate", "Teal", "Violet")
_FORMS = ("Angle", "Arch", "Circle", "Cloud", "Curve", "Dot", "Fold", "Grid",
          "Kite", "Line", "Prism", "Ribbon", "Shard", "Square", "Wave")
_TRADES = ("Atelier", "Ceramics", "Design", "Editions", "Gallery", "Glass",
           "Mosaics", "Press", "Prints", "Studio", "Textiles", "Workshop")


def make(n, seed):
    rng = Random(seed)
    hall = (3 * n + 4) // 5
    rows = []
    for i in range(n):
        # Zone zero is the hall. Most satellite venues host just one stall.
        offset = i - hall
        zone = 0 if offset < 0 else 1 + offset - offset // 8
        if i < hall and i % 11 == 1:
            # A second booth registered separately by the same exhibitor.
            name = " " + rows[-1][1].swapcase().replace(" ", "  ") + " "
        else:
            words = (rng.choice(_COLORS), rng.choice(_FORMS), rng.choice(_TRADES))
            name = rng.choice((" ", " ", "  ", "\u00a0")).join(words)
            if rng.randrange(4) == 0:
                name = name.upper()
        rows.append((zone, name, i + 1))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return max(1, n // 100)
