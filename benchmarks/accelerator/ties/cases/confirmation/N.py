import random

TITLE = "Board game editions by category and title"
DESCRIPTION = (
    "A shop exports pairs of board game editions in descending category order "
    "and shortlists them by ascending category code and then by title, "
    "ignoring case and extra whitespace."
)

_MODIFIERS = ("Amber", "Hidden", "Silent", "Golden", "Frozen", "Copper",
              "Emerald", "Lost", "Silver", "Ancient", "Secret", "Moonlit")
_PLACES = ("Gardens", "Towers", "Valleys", "Isles", "Markets", "Harbors",
           "Palaces", "Roads", "Temples", "Bridges", "Forests", "Castles")
_THEMES = ("Dawn", "Mist", "Stars", "Glass", "Shadows", "Autumn", "Ivory",
           "Dreams", "Fire", "Snow", "Jade", "Coral", "Thunder", "Dusk")


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        category = (n + 1) // 2 - i // 2
        # Some pairs list two editions of the same title.
        if i % 2 == 0 or rng.randrange(8):
            words = (rng.choice(_MODIFIERS), rng.choice(_PLACES), "of", rng.choice(_THEMES))
        title = rng.choice((" ", " ", "  ", "\t")).join(words)
        if rng.randrange(3) == 0:
            title = title.upper()
        rows.append((category, title, 90000 - i))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return max(1, n // 2)
