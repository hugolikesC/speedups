"""Volume sums with varied argument binding, arithmetic and update order."""


def cartons(n, length, /, width=7, height=900, *, step=2, rate=3):
    total = 0
    for t in range(n):
        face = length * width
        total += face * height
        length += step
        width += 2
        height -= 1
    return total * rate + 11


def racks(n, rows, columns, levels, reserved=0, *, multiplier):
    total = 0
    for t in range(n):
        total += rows * columns * levels - reserved
        rows += 1
        columns += 1
        levels += 2
        reserved += 3
    return total * multiplier - 5


def offcuts(n, length, width, height, trim, scale):
    total = 0
    for t in range(n):
        total -= length * width * height
        length -= trim
        width += 1
        height += 3
    return total * scale + 2


def expanding(n, length, width, height, step):
    total = 0
    for t in range(n):
        total += length * width * height
        length += step
        width += length  # This reads the updated length.
        height -= 1
    return total


def closing_rate(n, rows, columns, levels, rate):
    total = 0
    for t in range(n):
        total += rows * columns * levels
        rows += 1
        columns += 2
        levels += 3
        rate += 1
    return total * rate  # The final rate applies to the entire order.


def cases():
    return (
        (cartons, (513, 17), {}),
        (cartons, (385, 1, 2, 600), {"step": 0, "rate": -10**12}),
        (cartons, (507, 10**12), {"width": 10**12, "height": 10**9,
                                 "step": 10**10, "rate": 10**15}),
        (cartons, (501, 3), {"step": True, "rate": 1.5}),
        (cartons, (0, None), {"step": "unused", "rate": 2}),
        (cartons, (-4, 3), {"rate": None}),
        # Even a zero rate cannot suppress a failure on the last update.
        (cartons, (1, 3), {"step": None, "rate": 0}),
        (cartons, (800, 3), {"width": None, "rate": 0}),
        (cartons, (701.0, 3), {}),
        (cartons, (501,), {"length": 6}),
        (cartons, (507, 3, 2), {"width": 6}),
        (cartons, (507, 3, 2, 600, 1), {}),
        (racks, (420, 3, 8, 2), {"multiplier": 1}),
        (racks, (), {"reserved": 9, "levels": 2, "multiplier": -(2**80),
                     "columns": 7, "n": 641, "rows": 4}),
        (racks, (400, 4, 2, 3, 1), {}),
        (racks, (410, 1, 1, 1), {"multiplier": 0, "discount": 0}),
        (racks, (True, 5, 2, 3), {"multiplier": False}),
        (racks, (500, 3, 2, 4, []), {"multiplier": 1}),
        (expanding, (512, 7, 2, 800, 3), {}),
        (closing_rate, (510, 3, 4, 5, 0), {}),
        (closing_rate, (510, 3, 4, 5, -510), {}),
        (offcuts, (611, 1800, 17, 8, 2, 2**65 + 1), {}),
    )
