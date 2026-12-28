"""Normalize the unit column of fixed-width warehouse count records."""

_WIDTH = 16


def label():
    return "Warehouse count units for product catalog matching"


def unique(seed, n):
    product_base, first_bin = divmod(seed, 10000)
    rows = []
    for i in range(n):
        # Consecutive bins wrap once at most. A product can span several bins.
        location = (first_bin + i) % 10000
        product = 100000 + product_base + i // 3
        kind = product % 3
        quantity = (seed + 11 * i) % (500, 60, 8)[kind]
        unit = ("ecp" if location % 2 else "ECP")[kind]
        rows.append(f"{location:04d} {product:06d} {quantity:03d}{unit}")
    return tuple(rows)


def convert(item):
    return item[-1].upper()


def fast(items):
    # Each unit occupies the last character of a complete record.
    units = "".join(items)[_WIDTH - 1::_WIDTH]
    return tuple(units.upper())
