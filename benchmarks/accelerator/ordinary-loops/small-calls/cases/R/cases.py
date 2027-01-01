"""Grid work depends on both ranges, even when the second is inside a generator.

A large price can accompany a tiny grid. A short outer range can hide a
long row, and an empty outer range leaves the inner range unevaluated.
"""


def panel_price(rows, columns, price=1):
    return sum(
        price + row * column
        for row in range(rows)
        for column in range(columns)
    )


def scan_strips(strips):
    # Only the generator body contains the fixed width.
    return sum(
        (strip + 1) * (pixel + 1)
        for strip in range(strips)
        for pixel in range(521)
    )


def rack_load(bays, start, stop, step):
    return sum(
        (bay + 1) * level
        for bay in range(bays)
        for level in range(start, stop, step)
    )


def tiered_seating(tiers):
    return sum(
        tier + seat + 1
        for tier in range(tiers)
        for seat in range(tier + 1)
    )


def calibration_sheet():
    return sum(
        row + 2 * column
        for row in range(3)
        for column in range(401)
    )


def cases():
    return [
        (panel_price, (1, 383), {}),
        (panel_price, (16, 24), {}),
        (panel_price, (11,), {"columns": 35}),
        (panel_price, (2, 3), {"price": 10**12}),
        (panel_price, (385, 0), {}),
        (panel_price, (0, 10**12), {}),
        (panel_price, (0, None), {}),
        (panel_price, (1, None), {}),
        (panel_price, (2, 3), {"columns": 4}),
        (scan_strips, (0,), {}),
        (scan_strips, (1,), {}),
        (scan_strips, (), {"strips": 7}),
        (scan_strips, (True,), {}),
        (rack_load, (1, 192, -192, -1), {}),
        (rack_load, (1, 192, -193, -1), {}),
        (rack_load, (0, 1, 8, 0), {}),
        (rack_load, (1, 1, 8, 0), {}),
        (tiered_seating, (27,), {}),
        (tiered_seating, (28,), {}),
        (calibration_sheet, (), {}),
    ]
