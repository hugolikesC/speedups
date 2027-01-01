"""Bilingual dessert boards for a café chain's seasonal menu search.

The merchandiser checks French and English titles from rotating specials
alongside titles from retired flavours. Two export lists overlap, so some
queries repeat exactly. Each board is a fixed-size, space-padded UTF-8 record.
"""

from random import Random


_DESSERTS = (
    ("Crêpe", "crepe"), ("Éclair", "eclair"),
    ("Crème glacée", "ice cream"), ("Gâteau", "cake"),
    ("Biscuit sablé", "shortbread"), ("Soufflé", "souffle"),
    ("Gaufre liégeoise", "Liège waffle"), ("Crème dessert", "pudding"),
)

_FLAVOURS = (
    ("au citron", "Lemon"), ("à la fraise", "Strawberry"),
    ("à la pêche", "Peach"), ("au café", "Coffee"),
    ("à la vanille", "Vanilla"), ("au caramel salé", "Salted caramel"),
    ("à la noisette", "Hazelnut"), ("à la pistache", "Pistachio"),
    ("aux amandes", "Almond"), ("à la poire", "Pear"),
    ("au chocolat noir", "Dark chocolate"), ("au miel", "Honey"),
    ("à la mangue", "Mango"), ("à la framboise", "Raspberry"),
    ("à la noix de coco", "Coconut"), ("à l’orange", "Orange"),
    ("au thé vert", "Green tea"), ("au cassis", "Blackcurrant"),
    ("à la cerise", "Cherry"), ("à la cannelle", "Cinnamon"),
)


def _catalogue(flavours):
    return [
        (f"{dish} {flavour}".encode(), f"{taste} {dessert}".encode())
        for flavour, taste in flavours
        for dish, dessert in _DESSERTS
    ]


def generate(seed, count, length, terms):
    rng = Random(seed)
    flavours = list(_FLAVOURS)
    rng.shuffle(flavours)
    current = _catalogue(flavours[5:])
    retired = _catalogue(flavours[:5])
    rng.shuffle(current)

    files = []
    for number in range(count):
        menu = current.copy()
        special = menu.pop(number % len(menu))
        rng.shuffle(menu)
        board = bytearray(f"Desserts | Menu {number + 1:03d}\n".encode())
        for french, english in [special, *menu]:
            cents = 25 * rng.randint(12, 44)
            price = f"  {cents // 100},{cents % 100:02d} €\n".encode()
            row = french + b" / " + english + price
            if len(board) + len(row) > length:
                break
            board.extend(row)
        files.append(bytes(board).ljust(length, b" "))

    specials = [title for pair in current[:count] for title in pair]
    past = [title for pair in retired for title in pair]
    overlap = terms // 5
    distinct = terms - overlap
    discontinued = max(2, distinct // 4)
    words = specials[:2] + rng.sample(specials[2:], distinct - discontinued - 2)
    words.extend(rng.sample(past, discontinued))
    if overlap:
        words.extend([words[0], *rng.sample(words[1:], overlap - 1)])
    rng.shuffle(words)
    return tuple(files), tuple(words)
