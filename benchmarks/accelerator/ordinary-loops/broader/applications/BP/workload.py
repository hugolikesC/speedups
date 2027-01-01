"""Count printed pages for one proof copy of each catalog edition.

The first edition lists the existing products. Each subsequent edition
keeps every listing and adds a fixed batch of new products. A page holds
a fixed number of listings, and a partially filled page counts as one
printed page. The print shop needs the total across all editions.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial_products = rng.randint(60, 420)
    new_products = rng.randint(3, 25)
    per_page = rng.choice((8, 12, 15, 16, 20, 24))
    return n, initial_products, new_products, per_page


def total(editions, initial_products, new_products, per_page):
    products = initial_products
    pages = 0
    for _ in range(editions):
        pages += (products + per_page - 1) // per_page
        products += new_products
    return pages


def check(editions, initial_products, new_products, per_page):
    if editions == 0:
        return 0
    last_size = initial_products + (editions - 1) * new_products
    pages = 0
    # Count the editions that print each page number. A new page first
    # appears when the product count exceeds all preceding pages' capacity.
    for capacity_before in range(0, last_size, per_page):
        skipped = max(0, (capacity_before - initial_products) // new_products + 1)
        pages += editions - skipped
    return pages
