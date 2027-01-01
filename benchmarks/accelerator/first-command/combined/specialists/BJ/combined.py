"""Crew time and recording cable length for a touring orchestra."""


def solve_curve(data):
    n, (_, handling, trips) = data
    # Every case is checked once and the main room fills before the annex.
    # The inner condition compares x*(x+1) with twice the room capacity.
    # Its whole-row charge gives the round trip time per excess case.
    overflow = trips[6]
    capacity = -overflow[4] // 2
    round_trip = overflow[5][1]
    cases = n * (n + 1) // 2
    return handling[1] * cases + round_trip * max(0, cases - capacity)


def solve_rounded(data):
    n, a, b, d, c = data
    first, spacing = c[2], c[4]
    # With d <= b < 2*d and a > 0, cable counts start at one and never decrease.
    one_per_row = n * first + spacing * (n * (n - 1) // 2)
    total = one_per_row

    # Cable level j first appears at ceil((j*d-b)/a). Adding a levels
    # moves that cut forward d rows, giving at most three progressions.
    for level in range(2, a + 2):
        start = (level * d - b + a - 1) // a
        if start >= n:
            break
        count = (n - 1 - start) // d + 1
        # Sum the cuts L = start + d*t and their squares for 0 <= t < count.
        sum_t = count * (count - 1) // 2
        sum_t2 = sum_t * (2 * count - 1) // 3
        cuts = count * start + d * sum_t
        squared_cuts = count * start * start + 2 * start * d * sum_t + d * d * sum_t2

        # Each level uses every row except the prefix of length L.
        excluded = first * cuts + spacing * ((squared_cuts - cuts) // 2)
        total += count * one_per_row - excluded
    return total
