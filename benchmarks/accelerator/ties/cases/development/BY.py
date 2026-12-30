from random import Random


TITLE = "Household recycling guide for paper and cardboard"
DESCRIPTION = (
    "A recycling guide lists district entries by material stream and item name, "
    "with only paper and cardboard selected and matching names kept in submission order."
)

_ITEMS = (
    "Cardboard tube", "Catalog", "Cereal box", "Envelope",
    "Greeting card", "Magazine", "Newspaper", "Notebook",
    "Paper bag", "Paper egg carton", "Paper flyer", "Postcard",
    "Shipping box", "Shoe box", "Tissue box", "Wrapping paper",
)
_COLLECTION = ("Curbside", "Drop-off", "Both")


def make(n, seed):
    rng = Random(seed)
    rows = []
    for i in range(n):
        district, item = divmod(i, len(_ITEMS))
        rows.append(("Paper and cardboard", _ITEMS[item], district + 1, rng.choice(_COLLECTION)))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return max(1, n // 2)
