"""Check which readings contribute to high-power charges.

A filter can leave just the final reading, and a sign change can cancel
all but the central unit fee. Paired readings have separate row and cell
filters. A division in an unused pricing branch must remain unevaluated.
"""


def full(first, stop, centre):
    return sum(1 + (((i - centre) ** 2) ** 3) ** 2 for i in range(first, stop))


def active(first, stop, centre, cutoff):
    return sum(
        1 + (((i - centre) ** 2) ** 3) ** 2
        for i in range(first, stop) if i >= cutoff
    )


def signed(first, stop, centre, switch):
    return sum(
        1 + (((i - centre) ** 2) ** 3) ** 2
        if i < switch else -1 - (((i - centre) ** 2) ** 3) ** 2
        for i in range(first, stop)
    )


def omit(first, stop, missing):
    return sum((i ** 3) ** 3 for i in range(first, stop) if i != missing)


def pairs(rows, columns, open_rows):
    return sum(
        ((i * j + 1) ** 3) ** 2 if i < j else 5
        for i in range(rows) if i < open_rows
        for j in range(columns) if i <= j
    )


def discounted(n, limit, switch, divisor):
    return sum(
        ((i + 1) ** 3) ** 2 if i < switch else ((i + 1) ** 3) ** 2 // divisor
        for i in range(n) if i < limit
    )


def cases():
    stop = 10**15
    first = stop - 385
    centre = first + 192
    return [
        (full, (first + 1, stop, 0), {}),
        (full, (first, stop, 0), {}),
        (active, (first, stop, 0, first), {}),
        (active, (first, stop, 0, first + 1), {}),
        (active, (first, stop, 0), {"cutoff": stop - 1}),
        (active, (first, stop, 0, stop), {}),
        (signed, (first, stop, centre, centre), {}),
        (signed, (first, stop, centre, centre + 1), {}),
        (signed, (first, stop, 0, stop - 1), {}),
        (omit, (-193, 194, 0), {}),
        (omit, (-193, 194, -193), {}),
        (omit, (-193, 194, 193), {}),
        # The first three grids retain 383, 384 and 385 pairs.
        (pairs, (3, 383, 1), {}),
        (pairs, (8, 129, 3), {}),
        (pairs, (20, 34, 14), {}),
        (pairs, (20, 34, 0), {}),
        # Open the first discounted reading by extending the limit one step.
        (discounted, (410, 400, 400, 0), {}),
        (discounted, (410, 401, 400, 0), {}),
        (discounted, (410, 401, 400, 3), {}),
        (discounted, (410, 0, 0, 0), {}),
    ]
