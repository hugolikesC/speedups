"""Squared ledge error over all independent choices of stand components."""


def _moments(lots, radius):
    """Return piece count, signed error sum and squared error sum."""
    width = 2 * radius + 1
    first = second = 0
    if len(lots) <= width:
        count = 0
        for _, qty, _, error in lots:
            count += qty
            weighted = qty * error
            first += weighted
            second += weighted * error
        return count, first, second

    # Each integer error fits in one bin, regardless of the producing jig.
    bins = [0] * width
    for _, qty, _, error in lots:
        bins[error + radius] += qty
    for offset in range(1, radius + 1):
        high = bins[radius + offset]
        low = bins[radius - offset]
        first += (high - low) * offset
        second += (high + low) * offset * offset
    return sum(bins), first, second


def solve(data):
    nb, sb, qb = _moments(data["bases"], 3)
    np, sp, qp = _moments(data["posts"], 5)
    nd, sd, qd = _moments(data["desks"], 3)

    # First combine the two upward dimensions. The desk drop is subtracted.
    pairs = nb * np
    rise = sb * np + nb * sp
    rise_squared = qb * np + 2 * sb * sp + nb * qp
    return rise_squared * nd - 2 * rise * sd + pairs * qd
