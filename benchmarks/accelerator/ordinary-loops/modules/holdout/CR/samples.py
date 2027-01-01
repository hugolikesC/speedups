"""Small stock calculations near the end of a module, followed by section notes."""


def cases():
    trays = b"# One tray per shelf in the storage rack.\n" * 135
    sheets = b"sheets = 0\n" + b"sheets += 24\n" * 401 + b"\n"
    rolls = b"# Paper rolls\r\n# Width in millimetres\r\n" * 171
    bins = b"stock = 0\n" + b"stock += 12\nstock -= 3\n" * 480
    return (
        (
            trays
            + b"def tray_count(rows):\n"
            b"    count = 0\n    for row in range(rows):\n"
            b"        count += row + 1\n    return count\n\n"
            b"# Shipping rates\n# Prices quoted per full rack",
            trays.count(b"\n") + 1, "tray_count",
        ),
        (
            sheets
            + b"def free_sheets(n):\n"
            b"    free = 0\n    for i in range(n):\n"
            b"        if i < 10:\n            free += 2\n"
            b"        else:\n            free += 1\n"
            b"# Combine both grades before packing.\n    return free\n"
            b"# Wrapping\n# Separate paper and board\n",
            sheets.count(b"\n") + 1, "free_sheets",
        ),
        (
            rolls
            + b"def trim(n):\r\n\twaste = 0\r\n"
            b"\tfor i in range(n):\r\n\t\twaste += i * 3\r\n"
            b"\treturn waste\r\n\r\n# Offcuts (millimetres)\r\n"
            b"# Save the usable ends for the next run.\r\n",
            rolls.count(b"\n") + 1, "trim",
        ),
        (
            bins
            + b"def bin_space(n):\n"
            b'    """Count the spaces in the last aisle."""\n'
            b"    spaces = 0\n    for level in range(n):\n"
            b"        spaces += (\n            level + 4\n        )\n"
            b"    return spaces  # Include the end bins.\n\n"
            b"# Reorder levels\n# Review before opening a new aisle.\n"
            b"reserve = 6\n",
            bins.count(b"\n") + 1, "bin_space",
        ),
        (
            b"# Reusable boxes\n"
            b"def labels(n):\n    s = 0\n    for i in range(n):\n"
            b"        s += 2 * i\n    return s\n"
            b"\n# Label colours\n    # Blue for returns\n",
            2, "labels",
        ),
        (
            b"def load(n):\n    return 3 * n\n\n"
            b"def loaded(n):\n    s = 0\n    for i in range(n):\n"
            b"        s += i + 3\n    return s\n# Spare parts",
            4, "load",
        ),
        (
            trays
            + b"def inventory(n):\n    def shelves(k):\n"
            b"        return k * 4\n    return shelves(n)\n"
            b"# Shelf repairs\n# Parts list\n",
            trays.count(b"\n") + 2, "shelves",
        ),
        (
            sheets
            + b"def bundles(n):\n    return 4 * n\n"
            b"# Bundle weights\n# Use kilograms\n",
            sheets.count(b"\n") + 3, "bundles",
        ),
        (
            b'guide = """Packing example\n'
            b'def packs(n):\n    return 5 * n\n"""\n'
            b"def packs(n):\n    return 6 * n\n# Delivery zones\n",
            2, "packs",
        ),
    )
