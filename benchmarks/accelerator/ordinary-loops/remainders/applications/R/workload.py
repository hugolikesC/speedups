"""Calculate partial-page printing fees for a series of label orders.

The first order requests a starting number of labels. Each subsequent
order adds the same number to the previous order size. Orders are printed
separately. Full pages are covered by contract, and each label printed on
a partly filled last page costs an extra few cents. Return the total extra
charge in cents.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first_labels = rng.randint(1, 24)
    increase = rng.randint(1, 5)
    per_page = rng.choice((8, 10, 12, 16, 18, 21, 24, 30, 40))
    cents_per_label = rng.randint(2, 9)
    return n, first_labels, increase, per_page, cents_per_label


def total(n, first_labels, increase, per_page, cents_per_label):
    total = 0
    for i in range(n):
        labels = first_labels + i * increase
        total += (labels % per_page) * cents_per_label
    return total


def check(n, first_labels, increase, per_page, cents_per_label):
    # Keep only the part of each order left after removing whole pages.
    unpaged = first_labels
    billable = 0
    for _ in range(n):
        while unpaged >= per_page:
            unpaged -= per_page
        billable += unpaged
        unpaged += increase
    return billable * cents_per_label
