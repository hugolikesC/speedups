"""Count notebook and pen pairs priced at or below a budget in cents.

Group equal prices but retain their multiplicities. As notebook prices rise,
the most expensive eligible pen set can only get cheaper. Drop each distinct
pen price at most once and count every notebook at a given price together.
For short lists, a few binary searches avoid building both frequency tables.
"""

from bisect import bisect_right
from collections import Counter


def total(notebooks, pen_sets, budget):
    if not notebooks or not pen_sets:
        return 0

    if len(notebooks) + len(pen_sets) <= 64:
        prices = sorted(pen_sets)
        count = 0
        for notebook in notebooks:
            count += bisect_right(prices, budget - notebook)
        return count

    books = Counter(notebooks)
    pens = Counter(pen_sets)
    prices = sorted(pens)
    eligible = len(pen_sets)
    count = 0
    for notebook in sorted(books):
        limit = budget - notebook
        while prices and prices[-1] > limit:
            eligible -= pens[prices.pop()]
        if not eligible:
            break
        count += books[notebook] * eligible
    return count
