"""Bookshop quotes for a series of cumulative lesson booklets.

Each booklet adds one worksheet, so the order contains one copy of each
length from one page through the final lesson. The shop charges the cheaper
of two print schedules per booklet, plus one 125-cent packing fee per order.
All prices are in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    copy_fee = rng.randrange(20, 81, 5)
    press_rate = rng.randint(2, 7)

    # The copier has cheaper setup and dearer pages. Place the changeover
    # in the middle third of the order, capping the extra setup cost.
    last_copy = rng.randint(max(1, (n + 2) // 3), max(1, 2 * n // 3))
    extra_setup_limit = 900_000
    last_copy = min(last_copy, extra_setup_limit - 1)
    premium = rng.randint(1, min(5, extra_setup_limit // (last_copy + 1)))
    copy_rate = press_rate + premium
    press_fee = copy_fee + premium * last_copy + rng.randrange(premium)
    return n, copy_fee, copy_rate, press_fee, press_rate


def total(lessons, copy_fee, copy_rate, press_fee, press_rate):
    bill = 125
    for lesson in range(lessons):
        copier = copy_fee + copy_rate * (lesson + 1)
        press = press_fee + press_rate * (lesson + 1)
        if copier <= press:
            bill += copier
        else:
            bill += press
    return bill


def check(lessons, copy_fee, copy_rate, press_fee, press_rate):
    # Count booklets and pages on each machine. Ties go to the copier.
    threshold = (press_fee - copy_fee) // (copy_rate - press_rate)
    copied = min(lessons, max(0, threshold))
    copied_pages = copied * (copied + 1) // 2
    all_pages = lessons * (lessons + 1) // 2
    setup = copied * copy_fee + (lessons - copied) * press_fee
    pages = copied_pages * copy_rate + (all_pages - copied_pages) * press_rate
    return 125 + setup + pages
