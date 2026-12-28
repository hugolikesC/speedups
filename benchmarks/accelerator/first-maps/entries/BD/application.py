"""Shelf level letters for boxes in packing order."""


def label():
    return "Shelf level letters for packing slips"


def unique(seed, n):
    serial = (seed * 10007) % 10_000_000_000
    records = []
    for i in range(n):
        shelf, slot = divmod(seed * 131 + i, 24)
        row, level = divmod(shelf, 6)
        area, aisle = divmod(row, 30)
        # Two label printers use different cases for the level.
        levels = "abcdef" if row % 2 else "ABCDEF"
        zone = "ABCDEFGH"[area % 8]
        address = f"{zone}{aisle + 1:02d}-{levels[level]}{slot + 1:02d}"
        records.append(f"{address}/{(serial + i) % 10_000_000_000:010d}")
    return tuple(records)


def convert(item):
    return item[4].upper()


def fast(items):
    # Each scan is 18 ASCII characters. Extract the level column first.
    return tuple("".join(items)[4::18].upper())
