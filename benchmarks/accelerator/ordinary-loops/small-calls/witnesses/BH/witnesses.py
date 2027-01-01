"""Three small rates or offsets precede the large positional range bound."""


def timing_error(offset, drift, target, samples):
    """Sum squared differences from a target signal delay, in ticks squared."""
    return sum(
        (offset + drift * i - target) * (offset + drift * i - target)
        for i in range(samples)
    )


def preview_cost(pixel_rate, edge_rate, setup, stop):
    """Charge for pixels, perimeter and setup at each square preview size."""
    total = 0
    for side in range(1, stop):
        total += pixel_rate * side * side + 4 * edge_rate * side + setup
    return total


def witnesses():
    rows = []
    for args in (
        (0, 1, 0, 1_000_000),
        (17, -3, 2, 1_000_001),
        (-31, 2, 13, 100_000_000_001),
        (4, -1, 5, 10**15),
    ):
        offset, drift, target, n = args
        # Twice the error at i is ends + drift * (2*i - n + 1).
        # The centered terms sum to zero and their squares sum to
        # n*(n*n - 1)/3. Divide the squared doubled errors by four.
        ends = 2 * (offset - target) + drift * (n - 1)
        expected = n * (3 * ends * ends + drift * drift * (n * n - 1)) // 12
        rows.append((timing_error, args, {}, expected))

    for args in (
        (1, 2, 3, 1_000_001),
        (7, 1, 12, 1_000_002),
        (3, 0, 5, 2_097_153),
    ):
        pixel_rate, edge_rate, setup, stop = args
        # Sides 1 through k have triangular total length and square
        # areas summing to the kth square pyramidal number.
        k = stop - 1
        length = k * (k + 1) // 2
        area = k * (k + 1) * (2 * k + 1) // 6
        expected = pixel_rate * area + 4 * edge_rate * length + setup * k
        rows.append((preview_cost, args, {}, expected))
    return rows
