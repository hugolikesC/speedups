"""Crafting board orders, component prices and vendor inventory snapshots."""

from math import isqrt
from random import Random


def _inventory(rng, materials, limit):
    merchants = 3 + isqrt(materials)
    stalls = range(1, merchants + 1)
    for material in range(1, materials + 1):
        listings = rng.randint(1, min(len(stalls), limit, 5))
        for merchant in rng.sample(stalls, listings):
            # An available stack can cover even a double order of two units.
            stock = 4 * rng.randrange(8)
            yield int(stock > 0), merchant, material, stock


def _prices(rng, materials, limit):
    for material in range(1, materials + 1):
        # Coin amount, component, price term kind and remaining event days.
        yield rng.randint(1, 2), material, 0, 0
        if limit >= 2 and rng.randrange(4) == 0:
            change = rng.choice((-1, 1))
            yield change, material, 1 if change < 0 else 2, rng.randint(1, 7)


def _recipes(rng, items, materials, limit):
    choices = range(1, materials + 1)
    for item in range(1, items + 1):
        slots = min(rng.choice((1, 2, 2, 3, 3, 4)), materials, limit)
        for slot, material in enumerate(rng.sample(choices, slots), 1):
            yield rng.choice((1, 1, 2)), item, slot, material


def _orders(rng, n, items):
    # Featured items draw about a third of orders in addition to normal demand.
    featured = rng.sample(range(1, items + 1), max(1, items // 10))
    for ticket in range(1, n + 1):
        item = rng.randint(1, items) if rng.randrange(3) else rng.choice(featured)
        yield rng.choice((1, 1, 1, 2)), rng.randint(1, 64), item, ticket


def generate(seed, n):
    """Return the four tables, parent edges and the merchant label column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer order count from 1 through 8192")
    rng = Random(seed)
    items = max(1, n // 4)
    materials = max(1, n // 5)
    inventory = tuple(_inventory(rng, materials, n // materials))
    prices = tuple(_prices(rng, materials, n // materials))
    recipes = tuple(_recipes(rng, items, materials, n // items))
    orders = tuple(_orders(rng, n, items))
    tables = inventory, prices, recipes, orders
    edges = ((0, 2, 1), (0, 2, 3), (2, 1, 2))
    return tables, edges, 1
