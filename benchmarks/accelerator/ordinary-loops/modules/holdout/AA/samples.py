"""Locate generator totals across comments and continued filter conditions."""


def cases():
    header = b"# Each dispatch slot represents fifteen minutes.\n" * 113
    departures = header + b"""def departures(n):
    return sum(
        1
        for slot in range(n)
        if (
            # Operate on weekdays.
            (slot // 96) % 7 < 5
            # Service hours are [06:00, 22:00).
            and 24 <= slot % 96 < 88
            # Leave a break for the crew at noon.
            and slot % 96 != 48
        )
    )
def departures_today():
    return 63
"""
    first = header.count(b"\n") + 1

    shelves = b"""# Shelf numbers start at zero.
def usable(n, width):
    return sum(
        width for shelf in range(n)
        if (
            shelf >= 2  # bottom shelves are reserved
# Every eighth shelf carries a light fitting.
            and (shelf + 1) % 8 != 0

            and shelf < n - 1  # clearance above the top row
        )
    )
spare = 2
""" + b"# Shelf capacity is measured in whole boxes.\n" * 119

    discounts = b'''"""Earlier rule for the morning discount.

def discount(n):
    return sum(1 for hour in range(n) if hour % 24 < 9)
"""
def discount(n):
    return sum(
        1 for hour in range(n)
        if (
            6 <= hour % 24 < 10
            # Weekends use the regular price.
            and (hour // 24) % 7 < 5
        )
    )
'''

    rows = b"""def seats(n):
    def capacity(row):
        return 12 + row

    return sum(
        capacity(row)
        for row in range(n)
        if (
            row != 3  # aisle
            and row != 7  # exit
        )
    )
""".replace(b"\n", b"\r\n")

    packs = b"""unit = 4
def packs(n):
    return sum(
        size // 4 for size in range(n)
        if size >= 4  # one full pack
        and size % 4 == 0  # no loose pieces
    )"""

    return (
        (departures, first, "departures"),
        (departures, first + 1, "departures"),
        (shelves, 2, "usable"),
        (shelves, 2, "use"),
        (discounts, 3, "discount"),
        (discounts, 6, "discount"),
        (rows, 2, "capacity"),
        (rows, 1, "seats"),
        (packs, 2, "packs"),
    )
