"""Small totals that distinguish power, sign and floor grouping."""


def panel_cost(n):
    total = 0
    for i in range(n):
        total += 4 * i**2 + 3 * i + 1
    return total


def error_change(n, shift):
    total = 0
    for i in range(n):
        total += -i**2 + (shift - i)**2
    return total


def deviation_moment(n, center, exponent):
    total = 0
    for i in range(n):
        total += (i - center) ** exponent
    return total


def alternating_balance(n):
    total = 0
    for i in range(n):
        total += (-1) ** i * (i + 1)
    return total


def binary_square_layouts(n):
    total = 0
    for i in range(n):
        total += 2 ** i ** 2
    return total


def reciprocal_weights(n, start, progress):
    total = 0
    for i in range(n):
        progress[0] = i
        total += (start - i) ** -1
    return total


def signed_rounding_loss(n, unit):
    total = 0
    for i in range(n):
        total += -i // unit + i // unit
    return total


def lag_blocks(n, unit):
    total = 0
    for i in range(n):
        total += (-i) ** +2 // unit
    return total


def pallet_credits(n, width):
    total = 0
    for i in range(n):
        total += 3 * (i - 2) // -width**2 * 5
    return total


def staged_allocation(n, batch, group):
    total = 0
    for i in range(n):
        total += (i - 7) * 2 // batch // group
    return total


def cases():
    yield panel_cost, (15,), {}
    yield panel_cost, (0,), {}
    yield error_change, (9, 0), {}
    yield error_change, (9,), {"shift": -3}
    yield alternating_balance, (12,), {}
    yield alternating_balance, (13,), {}
    yield binary_square_layouts, (5,), {}
    for exponent in (0, 2, 3, 4, 2.0, -1, "2"):
        yield deviation_moment, (7, 3), {"exponent": exponent}
    yield deviation_moment, (0, 0, -1), {}
    yield deviation_moment, (4, -1, -2), {}
    yield reciprocal_weights, (5, 3, [-1]), {}
    yield reciprocal_weights, (3, 4, [-1]), {}
    yield reciprocal_weights, (0, 0, [-1]), {}
    for unit in (3, -3, 2.0, 0):
        yield signed_rounding_loss, (11, unit), {}
    yield lag_blocks, (9, 4), {}
    yield pallet_credits, (13, 2), {}
    yield pallet_credits, (13, -3), {}
    yield pallet_credits, (0, 0), {}
    yield pallet_credits, (4, 0), {}
    yield staged_allocation, (21, 3, 2), {}
    yield staged_allocation, (21, 3, -2), {}
    yield staged_allocation, (21, -3, -2), {}
    yield staged_allocation, (3, 1, 0), {}
