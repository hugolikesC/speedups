"""Sum the registration costs of the leftward printhead sweep."""


def solve(n, left, rel, right, yes, no, total):
    """Use one cycle of the turn positions, including for negative columns.

    At position p the requested column is floor((p + travel/2) / grid).
    The fractional half subpixel cannot change that floor for integral p.
    Thus the request exceeds the turn column precisely when the low bits
    of p reach grid - floor(travel/2). This uses the generated power-of-two
    grid and the strict comparison. The two charges are ticks * (1 + y²).

    Odd travel visits each residue once in a cycle of grid samples.
    Moving ahead one cycle shifts the position by grid * step, hence
    shifts the column by step and preserves the tick count. Only the
    first cycle's small column values enter the loops.
    """
    if not n:
        return 0
    step, start, grid = left
    normal = no[0]
    delayed = yes[0]
    crossing = (-step) // 2
    threshold = grid - crossing
    mask = grid - 1
    shift = mask.bit_length()

    # A single cycle or less has no repeated phases. Grid is at most 64.
    if n <= grid:
        if n == 1:
            y = start >> shift
            return (delayed if start & mask >= threshold else normal) * (1 + y * y)
        cost = 0
        for p in range(start, start + n * step, step):
            y = p >> shift
            ticks = delayed if p & mask >= threshold else normal
            cost += ticks * (1 + y * y)
        return cost

    cycles, tail = divmod(n, grid)
    drift = cycles * step
    split = start + tail * step

    # Collect the two weighted moments of the partial cycle at its
    # original positions. Apply the entire displacement in one operation.
    first = second = extra = 0
    if tail:
        weight = 0
        for p in range(start, split, step):
            y = p >> shift
            ticks = delayed if p & mask >= threshold else normal
            weight += ticks
            wy = ticks * y
            first += wy
            second += wy * y
        extra = second + 2 * drift * first + (1 + drift * drift) * weight

    # Finish those same moments for a full cycle. Exactly 'crossing'
    # residues pay the delayed charge, irrespective of the starting phase.
    for p in range(split, start + grid * step, step):
        y = p >> shift
        wy = (delayed if p & mask >= threshold else normal) * y
        first += wy
        second += wy * y
    weight = threshold * normal + crossing * delayed
    if cycles == 1:
        return extra + second + weight

    # Sum ticks * (1 + (y + j*step)²) over j = 0, ..., cycles-1.
    # The factor of six clears both the linear and quadratic sum divisors.
    last = drift - step
    base = second + weight + last * first
    return extra + cycles * (6 * base + weight * last * (2 * drift - step)) // 6
