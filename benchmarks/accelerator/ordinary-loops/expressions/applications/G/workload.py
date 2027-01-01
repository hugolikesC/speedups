"""Count listing pages for one proof copy of each weekly catalogue.

The first edition lists the opening stock. A fixed number of new items
joins the catalogue each week. Every edition starts on a fresh page, so its
last page counts even when only partly filled. Covers are excluded.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    items_per_page = rng.choice((8, 12, 15, 16, 20, 24, 30))
    opening_items = rng.randint(20, 250)
    weekly_additions = rng.randint(1, 18)
    return n, opening_items, weekly_additions, items_per_page


def total(weeks, opening_items, weekly_additions, items_per_page):
    pages = 0
    items = opening_items
    for week in range(weeks):
        pages += (items + items_per_page - 1) // items_per_page
        items += weekly_additions
    return pages


def check(weeks, opening_items, weekly_additions, items_per_page):
    if weeks == 0:
        return 0
    # Count how many editions contain each page of the final catalogue.
    last_items = opening_items + (weeks - 1) * weekly_additions
    copies = 0
    for first_item in range(1, last_items + 1, items_per_page):
        first_week = 0
        if first_item > opening_items:
            first_week = 1 + (first_item - opening_items - 1) // weekly_additions
        copies += weeks - first_week
    return copies
