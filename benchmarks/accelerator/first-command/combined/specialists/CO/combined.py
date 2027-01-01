"""Exact assembly wages and watering time for the flower market."""

from math import isqrt


def _surplus(n, day, gain, height):
    # The surge is positive at offsets from -reach to reach. The festival
    # day is at least the radius, so the left end never precedes day zero.
    reach = isqrt((height - 1) // gain)
    if n <= day - reach:
        return 0
    if n > day + reach:
        return (2 * reach + 1) * (3 * height - gain * reach * (reach + 1)) // 3

    # F(t) = t*(t-1)*(2*t-1)/6 satisfies F(t+1)-F(t) = t*t
    # even for negative offsets. Sum from -reach up to but excluding stop.
    stop = n - day
    squares = (stop * (stop - 1) * (2 * stop - 1)
               + reach * (reach + 1) * (2 * reach + 1)) // 6
    return (stop + reach) * height - gain * squares


def solve_curve(data):
    n, (_, wages, supplement) = data
    _, regular, (_, base, extra) = wages
    _, premium, overtime = supplement

    # Both tests describe positive parts of parabolas with the same peak
    # day and curvature. The spare capacity lowers the second peak.
    gain = -extra[2]
    day = extra[3] // (2 * gain)
    shift = gain * day * day
    orders = n * base + _surplus(n, day, gain, extra[4] + shift)
    excess = _surplus(n, day, gain, overtime[4] + shift)
    return regular * orders + premium * excess


def solve_rounded(data):
    n, a, b, d, c = data
    if n == 0:
        return 0

    # Pouring time and the walking cost of one trip are both linear in x.
    sx = n * (n - 1) // 2
    initial, rem = divmod(b, d)
    height = (a * (n - 1) + rem) // d
    total = c[0] * n + c[1] * sx + (initial + height) * (c[2] * n + c[4] * sx)

    # We charged the maximum trip count at every stall. For each extra
    # trip, subtract the walk at all stalls before its first required use.
    # The first positions for trips i and i+a differ by d. There are at
    # most three progressions because vase counts grow by 1 to 3 per stall.
    for i in range(1, min(a, height) + 1):
        first = (i * d - rem + a - 1) // a
        count = (height - i) // a + 1
        sk = count * (count - 1) // 2
        sk2 = sk * (2 * count - 1) // 3

        # A prefix of length L = first + k*d has walking cost
        # c[2]*L + c[4]*(L*L-L)/2. Sum its two powers together.
        lengths = count * first + d * sk
        squares = count * first * first + 2 * first * d * sk + d * d * sk2
        total -= c[2] * lengths + c[4] * (squares - lengths) // 2
    return total
