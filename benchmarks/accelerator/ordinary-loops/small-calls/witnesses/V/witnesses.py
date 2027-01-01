"""Counting tasks with large keyword-only limits and reordered arguments.

The first task counts seats when each successive row adds the same number
of seats. The second counts pixels in one square image per integer side
length from first up to, but excluding, stop.
"""


def seats(*, front=15, extra=2, rows=100_000_000_019):
    return sum(row * extra + front for row in range(rows))


def pixels(first=1, *, stop=2_000_001):
    total = 0
    for side in range(first, stop):
        total += side * side
    return total


def witnesses():
    # Each row contributes the front count. Pairing row numbers from
    # opposite ends gives n * (n - 1) / 2 increments in all.
    n = 100_000_000_019
    increments = n * (n - 1) // 2
    m = 1_000_000
    shorter = m * (m - 1) // 2

    # The sum of squares below k is k * (k - 1) * (2*k - 1) / 6.
    # Subtract the omitted prefix when the first image is larger than 1.
    k = 2_000_001
    full = k * (k - 1) * (2 * k - 1) // 6
    cut = 37 * 36 * 73 // 6
    limit = m + 37
    below_limit = limit * (limit - 1) * (2 * limit - 1) // 6

    return [
        (seats, (), {}, 15 * n + 2 * increments),
        (seats, (), {"extra": 3, "front": 11}, 11 * n + 3 * increments),
        (seats, (), {"front": 21, "extra": 0}, 21 * n),
        (seats, (), {"rows": m, "extra": 4, "front": 17}, 17 * m + 4 * shorter),
        (pixels, (), {}, full),
        (pixels, (37,), {}, full - cut),
        (pixels, (), {"stop": limit, "first": 37}, below_limit - cut),
    ]
