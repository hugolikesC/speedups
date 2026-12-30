"""Registration cards for a fictional flower show."""
import random


TITLE = "Flower show bench plan by class and arrangement height"
DESCRIPTION = (
    "Stewards lay out the full show in class number order, placing the shortest "
    "arrangements first within each class. Entries of equal height in a class "
    "keep their registration order."
)

_CLASSES = (
    (11, "Miniature garden", 6, 15),
    (12, "Flowers in a teacup", 12, 25),
    (21, "Table centrepiece", 10, 24),
    (22, "Fruit and flowers", 20, 50),
    (31, "Basket display", 25, 55),
    (32, "Hand-tied bouquet", 25, 60),
    (41, "Tall vase", 50, 110),
    (42, "Pedestal display", 90, 165),
)
_PALETTES = ("Cream and gold", "Apricot", "Silver and white", "Violet", "Rose pink")


def make(n, seed):
    rng = random.Random(seed)
    cards = []
    for ticket in range(1, n + 1):
        number, theme, low, high = rng.choice(_CLASSES)
        height_cm = rng.randint(low, high)
        cards.append((f"E{ticket:04d}", number, theme, height_cm, rng.choice(_PALETTES)))
    return tuple(cards)


def primary(row):
    return row[1]


def secondary(row):
    return row[3]


def limit(n):
    return None
