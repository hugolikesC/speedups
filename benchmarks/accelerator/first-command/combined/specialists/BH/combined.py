"""Closed inspection counts and a short board purchase calculation."""


def solve_curve(data):
    n, (_, (_, per_tile, inspection), setup) = data
    opening = -inspection[4]
    closing = inspection[6]
    tiles, sample = closing[5], closing[6]

    # The only sampled sets lie between the two full inspection windows.
    # A short lot has no such gap, even if the windows overlap.
    middle = max(0, -closing[4] - opening)
    checked = n * tiles - middle * (tiles - sample)

    # The jig delay counts down from opening, possibly stopping early.
    first = min(n, opening)
    delay = first * (2 * opening - first + 1) // 2
    return per_tile * checked + setup[5][1] * delay


def solve_rounded(data):
    n, growth, offset, capacity, c = data
    # Only the constant, order index and board count carry charges.
    base = n * c[0] + c[1] * (n * (n - 1) // 2)
    initial, offset = divmod(offset, capacity)
    boards = n * initial

    # Growth starts below capacity. Count orders needing each extra board.
    # In reverse order of board number these counts are
    # floor((capacity*j + remainder)/growth) for j below the new n.
    # Removing their whole parts leaves the same problem with smaller
    # capacity. The initial capacity is at most 32 blanks.
    while growth:
        n, remainder = divmod(growth * n + offset, capacity)
        if not n:
            break
        step, residue = divmod(capacity, growth)
        start, offset = divmod(remainder, growth)
        boards += n * (2 * start + (n - 1) * step) // 2
        growth, capacity = residue, growth
    return base + c[2] * boards
