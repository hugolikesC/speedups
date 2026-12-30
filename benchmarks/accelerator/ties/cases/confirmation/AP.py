import random


TITLE = "Farm stand pickup bins by ticket and product"
DESCRIPTION = (
    "The farm stand lists up to 20 labeled bins by ascending pickup ticket number "
    "and then product name, keeping scan order for ties."
)
_PRODUCTS = ("Apples", "Carrots", "Corn", "Kale", "Onions", "Pears", "Potatoes", "Tomatoes")


def make(n, seed):
    rng = random.Random(seed)
    first = rng.randrange(10000, 90000)
    extra = n // 16
    bins = [(first + i, rng.choice(_PRODUCTS), f"B{i + 1:04d}") for i in range(n - extra)]

    # A second bin holds overflow of the same product or another part of the order.
    for ticket, product, _ in rng.sample(bins, extra):
        if rng.randrange(2):
            product = rng.choice(_PRODUCTS)
        bins.append((ticket, product, f"B{len(bins) + 1:04d}"))

    rng.shuffle(bins)
    return tuple(bins)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(20, n)
