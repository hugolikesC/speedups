"""Sum the guide wear model over its nested, symmetric drive bands."""

from math import isqrt


def _load(n, start, mean2, split, pitch, neutral2):
    """Sum preload plus absolute displacement on [start, n - start)."""
    width = n - 2 * start
    total = width * mean2 // 2
    if split > start:
        # Reverse the sign of negative displacements, not the preload.
        count = min(width, split - start)
        total += count * (neutral2 - pitch * (2 * start + count - 1))
    return total


def solve(n, expr):
    if not n:
        return 0
    _, movement, endpoint = expr
    _, pitch, excess = movement
    _, weighted, allowance = excess
    _, load, speed = weighted
    _, preload, deviation = load
    neutral = -deviation[4]
    _, _, _, last, neg_high, fast, lower = speed
    neg_low, medium, slow = lower[4], lower[5], lower[6]

    # Every band has midpoint last/2. First sum the signed linear load.
    neutral2 = 2 * neutral
    mean2 = 2 * preload + pitch * last - neutral2
    split = (neutral + pitch - 1) // pitch
    total = slow * _load(n, 0, mean2, split, pitch, neutral2)

    # Each higher band adds just the increase over the preceding rate.
    # For a threshold h, (2*x - last)^2 <= last^2 - 4*h.
    square = last * last
    low_disc = square + 4 * neg_low
    if low_disc >= 0:
        left = (n - isqrt(low_disc)) // 2
        total += (medium - slow) * _load(n, left, mean2, split, pitch, neutral2)
        high_disc = square + 4 * neg_high
        if high_disc >= 0:
            left = (n - isqrt(high_disc)) // 2
            total += (fast - medium) * _load(n, left, mean2, split, pitch, neutral2)

    return pitch * (total - n * allowance) + (1 if n == 1 else 2) * endpoint[5]
