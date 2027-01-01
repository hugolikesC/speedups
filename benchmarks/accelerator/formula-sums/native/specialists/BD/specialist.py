"""Price a linearly growing bin fleet with a fixed credit per full rack.

The bin count sums as an arithmetic progression. Count full racks separately
by summing floor((step*x + base) / size) over weeks, with no carryover.
This uses a fixed positive rack size and nonnegative fleet growth. Changing
the credit or rack size from week to week would require a different sum.
"""


def total(params):
    n = params["n"]
    if not n:
        return 0
    base, step, size = params["start"], params["add"], params["size"]
    bins = n * (2 * base + (n - 1) * step) // 2
    racks = 0
    while True:
        # Whole racks in the starting count contribute every week.
        if base >= size:
            whole, base = divmod(base, size)
            racks += n * whole
        # The last billed week is n - 1. The one-past value below makes
        # it possible to count occupied weeks by rounding down.
        top = step * n + base
        if top - step < size:
            break

        # Count weeks per rack instead. With top = q*size + r, rack j
        # is full for ((q-j)*size + r) // step weeks, j from 1 through q.
        # Strip the whole part of size/step and sum the resulting ramp.
        n, base = divmod(top, size)
        slope, remainder = divmod(size, step)
        racks += slope * n * (n - 1) // 2
        size, step = step, remainder  # Euclidean reduction

    return params["unit"] * bins - params["credit"] * racks
