"""Price the wall tiers separately from the square sections and handling."""


def _sections(n, a, b, d, total):
    """Sum y*(y+1) by removing shortfalls from a straight upper edge."""
    if n <= 2:
        width = b // d
        area = width * (width + 1)
        if n == 2:
            width = (b + a) // d
            area += width * (width + 1)
        return area

    slope, r = divmod(a, d)
    base, s = divmod(b, d)
    if 2 * r > d:
        # Replacing y by -y-1 preserves y*(y+1). The reflected numerator
        # is -a*x-b-1, with the smaller positive slope remainder d-r.
        slope, r = -slope - 1, d - r
        base, s = -base - 1, d - 1 - s

    # All nine width and pitch combinations have a nonzero remainder.
    # Only the 105 cm panel on the 80 cm grid has uneven jump spacing.
    stride, uneven = divmod(d, r)
    if uneven:
        return total(n, a, b, d, (0, 0, 1, 0, 0, 1, 0, 0, 0, 0))

    height = (r * (n - 1) + s) // d
    top = base + height
    # Start with slope*x + top at every position.
    area = n * top * (top + 1)
    area += slope * n * (n - 1) * (6 * top + 3 + slope * (2 * n - 1)) // 6
    if not height:
        return area

    # Jump j starts at L = start + stride*j. Before it, remove the
    # increment 2*(slope*x + base + j + 1) for each of the first L stands.
    start = stride - s // r
    pairs = height * (height - 1) // 2
    lengths = height * start + stride * pairs
    weighted = start * pairs + stride * pairs * (2 * height - 1) // 3
    return (area - (slope * (start - 1) + 2 * (base + 1)) * lengths
            - (slope * stride + 2) * weighted)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, wall, deck = expr
    first = wall[1][1]
    tariff = wall[2]
    rate = deck[1][1]
    if n == 1:
        # The first stand has at most three panels and 6*7 sections.
        # It always pays the standard price with no excess handling.
        width = b // d
        return first * tariff[6] + rate * width * (width + 1)

    # At most two price changes. In each tier multiply the number of
    # stands by the sum of the first and last panel counts, then halve.
    bias = 2 * first - 1
    lo = twice = 0
    while type(tariff) is tuple:
        stop = -tariff[5]
        if stop >= n:
            tariff = tariff[6]
            break
        twice += (stop - lo) * (stop + lo + bias) * tariff[6]
        lo, tariff = stop, tariff[7]
    walls = (twice + (n - lo) * (n + lo + bias) * tariff) // 2

    allowance = -deck[2][5]
    handling = deck[2][6][1]
    # The thirteenth stand spans at least 14*75 + 10 cm. Even on the
    # largest grid that needs 11*12 sections, above every allowance.
    covered = 0
    remaining = n
    for _ in range(min(n, 12)):
        width = b // d
        pieces = width * (width + 1)
        if pieces > allowance:
            break
        covered += pieces
        remaining -= 1
        b += a

    price = walls + covered * rate
    if remaining:
        pieces = _sections(remaining, a, b, d, total)
        price += (rate + handling) * pieces - allowance * handling * remaining
    return price
