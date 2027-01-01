"""Total the handling fees for shipping containers waiting at a yard.

The yard loads a fixed number of items each hour. All loaded items stay
until dispatch. At the end of each hour the yard applies a signed rate in
cents per item to the entire load, including that hour's new items.
A positive total is a fee and a negative total is a credit, both in cents.

Starting with five items and loading three per hour gives counts of eight
and eleven on the first two bills.

>>> total(2, 5, 3, 2)
38
>>> total(1, 5, 3, -2)
-16
>>> total(0, 5, 3, 2)
0
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    opening_items = rng.randint(0, 800)
    items_per_hour = rng.randint(10, 150)
    cents_per_item = rng.choice((-1, 1)) * rng.randint(1, 8)
    return n, opening_items, items_per_hour, cents_per_item


def total(hours, opening_items, items_per_hour, cents_per_item):
    balance = 0
    loaded = opening_items
    for hour in range(hours):
        loaded += items_per_hour
        balance += loaded * cents_per_item
    return balance


def check(hours, opening_items, items_per_hour, cents_per_item):
    # Each new batch is billed for one fewer hour than the preceding batch.
    batch_hours = hours * (hours + 1) // 2
    item_hours = opening_items * hours + items_per_hour * batch_hours
    return item_hours * cents_per_item
