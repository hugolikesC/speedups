from random import Random


TITLE = "Atlas gazetteer by place name and map reference"
DESCRIPTION = (
    "A printed atlas lists features alphabetically by name, then by sheet number "
    "and grid cell. Entries tied on both keys keep their survey order."
)


def make(n, seed):
    rng = Random(seed)
    stems = (
        "Alder", "Bracken", "Cinder", "Cloud", "Clover", "Dovewing", "Dusk",
        "Ember", "Fern", "Flint", "Fox", "Gorse", "Hazel", "Hearth", "Kite",
        "Larch", "Lark", "Mallow", "Moss", "Nettle", "Otter", "Pebble", "Pine",
        "Reed", "Ripple", "Silver", "Sorrel", "Thistle", "Willow", "Wren", "Yew",
    )
    endings = (
        "barrow", "beck", "bourne", "bridge", "brook", "bury", "cross", "dale",
        "fell", "field", "fold", "ford", "gate", "haven", "hill", "holm", "mere",
        "moor", "ridge", "stead", "stone", "vale", "wick", "wood", "wold",
    )
    modifiers = ("East", "West", "North", "South", "Upper", "Lower", "Little", "Old")
    rows = []
    for survey_id in range(1, n + 1):
        if rows and rows[-1][2] in ("town", "village") and rng.randrange(5) == 0:
            name, reference = rows[-1][:2]
            feature = "station"
        else:
            name = rng.choice(stems) + rng.choice(endings)
            if rng.randrange(3) == 0:
                name = rng.choice(modifiers) + " " + name
            reference = f"{rng.randint(1, 160):03d} {rng.choice('ABCDEFGH')}{rng.randint(1, 9)}"
            feature = rng.choice(("town", "village", "hamlet", "parish"))
        rows.append((name, reference, feature, survey_id))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return None
