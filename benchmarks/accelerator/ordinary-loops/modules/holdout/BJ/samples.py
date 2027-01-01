"""CRLF modules with commented examples before, inside and after live totals."""


def cases():
    rolls = (
        b"# Example for a single roll\r\n"
        b"# def labels(n):\r\n"
        b"#     return 8 * n\r\n"
        b"\r\n"
        b"def labels(n):\r\n"
        b"    count = 0\r\n"
        b"    for roll in range(n):\r\n"
        b"        count += 8 + roll\r\n"
        b"    return count\r\n"
    )

    example = (
        b"# Example for a square panel\r\n"
        b"# def tiles(side):\r\n"
        b"#     return side * side\r\n"
        b"# tiles(4) == 16\r\n"
        b"\r\n"
    )
    notes = example * 54
    panels = notes + (
        b"def tiles(n):\r\n"
        b"    needed = 0\r\n"
        b"    for side in range(n):\r\n"
        b"        needed += side ** 2\r\n"
        b"    return needed\r\n"
        b"\r\n"
        b"spare = 3\r\n"
    )
    panel_line = notes.count(b"\n") + 1

    packing = (
        b"def cartons(n):\r\n"
        b"    boxes = 0\r\n"
        b"    for row in range(n):\r\n"
        b"        boxes += row + 1\r\n"
        b"    return boxes\r\n"
        b"\r\n"
        b"def reserve(n):\r\n"
        b"    return n + 2\r\n"
    ) + (
        b"# Previous layout\r\n"
        b"# def cartons(n):\r\n"
        b"#     return 3 * n\r\n"
        b"# cartons(3) == 9\r\n"
    ) * 70

    counters = (
        b"def points(n):\r\n"
        b"    score = 0\r\n"
        b"# Example with no bonus\r\n"
        b"# def points(n):\r\n"
        b"#     return n\r\n"
        b"    for turn in range(n):\r\n"
        b"        score += 1 + turn\r\n"
        b"    return score\r\n"
        b"\r\n"
        b"rounds = 5\r\n"
    )

    pricing = (
        b"# Example call\r\n"
        b"# cost(2, 5) == 11\r\n"
        b"def cost(\r\n"
        b"    n,\r\n"
        b"    base,\r\n"
        b"):\r\n"
        b"    cents = 0\r\n"
        b"    for i in range(n):\r\n"
        b"        cents += base + i\r\n"
        b"    return cents\r\n"
    )
    return (
        (rolls, 5, "labels"),
        (rolls, 2, "labels"),
        (panels, panel_line, "tiles"),
        (panels, panel_line - 4, "tiles"),
        (packing, 1, "cartons"),
        (packing, 7, "cartons"),
        (counters, 1, "points"),
        (counters, 4, "points"),
        (pricing, 3, "cost"),
        (pricing, 4, "cost"),
    )
