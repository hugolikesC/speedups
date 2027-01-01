"""Distinguish real totals from examples between documentation sections.

The sample definitions start in column zero inside triple-double-quoted
strings at module scope, in a guide or in the target's own docstring.
"""


def cases():
    notes = b"# The route log records a distance in whole metres.\n" * 112
    route = notes + (
        b"def start(k):\n"
        b"    return 2 + k\n"
        b'guide = """Distance rules\n'
        b"\n"
        b"Example for equal legs\n"
        b"def metres(n):\n"
        b"    return 3 * n\n"
        b"\n"
        b"Longer routes\n"
        b"Each successive leg adds one metre.\n"
        b'"""\n'
        b"\n"
        b"def metres(n):\n"
        b"    distance = 0\n"
        b"    for i in range(n):\n"
        b"        distance += 3 + i\n"
        b"    return distance\n"
    )
    bill = (
        b"# Charges in cents\n"
        b"def charge(n):\n"
        b'    """Total the fees for n deliveries.\n'
        b"\n"
        b"Example with a flat fee\n"
        b"def charge(n):\n"
        b"    return 5 * n\n"
        b"\n"
        b"Volume pricing\n"
        b"The first delivery costs five cents and the next costs six.\n"
        b'    """\n'
        b"    fee = 0\n"
        b"    for i in range(n):\n"
        b"        fee += i + 5\n"
        b"    return fee\n"
        b"def credit(n):\n"
        b"    return n + 1\n"
    ) + b"# Each entry represents one completed delivery.\n" * 120
    steps = (
        b'"""Square tiles\r\n'
        b"\r\n"
        b"One layer\r\n"
        b"def tiles(k):\r\n"
        b"    return k * k\r\n"
        b"\r\n"
        b"All layers\r\n"
        b"Add the layers from side one through side n.\r\n"
        b'"""\r\n'
        b"def tiles(n):\r\n"
        b"    count = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        count += (i + 1) ** 2\r\n"
        b"    return count"
    )
    cartons = (
        b"def packs(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += i + 1\n"
        b"    return s\n"
        b'packing_note = """Small cartons\n'
        b"\n"
        b"Single carton example\n"
        b"def pack(n):\n"
        b"    return 2 * n\n"
        b"\n"
        b"Large cartons\n"
        b"Allow one extra item per carton.\n"
        b'"""\n'
        b"def pack(n):\n"
        b"    s = 0\n"
        b"    for i in range(n):\n"
        b"        s += 2 * i + 1\n"
        b"    return s\n"
    )
    return (
        (route, 112 + 13, "metres"),
        (route, 112 + 6, "metres"),
        (bill, 2, "charge"),
        (bill, 6, "charge"),
        (steps, 10, "tiles"),
        (steps, 4, "tiles"),
        (cartons, 1, "packs"),
        (cartons, 1, "pack"),
        (cartons, 9, "pack"),
        (cartons, 15, "pack"),
    )
