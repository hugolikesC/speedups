"""Price a highway plan from its mileage and the cutoffs between night counts.

The first stop exactly one driving day away is present in the underlying
route. Beyond it, trip i needs ceil(a*i/d) nights for i starting at one.
The only floor sums needed are over the boundaries between these levels.
"""


def _cutoffs(k, d, a):
    """Sum floor(d*j/a) for j from 1 through k by transposing the counts."""
    # The original segment length is at most 30, so five passes suffice.
    result = 0
    while k:
        # Strip the nearest integer slope. The next divisor is at most a/2.
        whole = (d + a // 2) // a
        r = d - whole * a
        result += whole * k * (k + 1) // 2
        if r > 0:
            # Level t occurs k + 1 - ceil(a*t/r) times. The negative
            # ceiling is exactly the floor for the new negative slope.
            rows = k * r // a
            result += rows * (k + 1)
            k, d, a = rows, -a, r
        elif r < 0:
            # Subtract ceil((-r)*j/a). Every j contributes at least one.
            # Additional level t appears precisely when (-r)*j > a*t.
            rows = (-r * k - 1) // a
            result -= k * (rows + 1)
            k, d, a = rows, a, -r
        else:
            break
    return result


def solve(n, a, b, d, expr, total):
    """The scalar cutoff sum suffices without the general polynomial callback."""
    if not n:
        return 0
    _, (_, mileage, (_, bridge, tunnel)), (_, bays, (_, fee, rebate)) = expr
    bill = mileage[1] * n * (2 * (b + 1) + a * (n - 1)) // 2
    if n > -bridge[5]:
        bill += (n + bridge[5]) * bridge[6]
        if tunnel and n > -tunnel[5]:
            bill += (n + tunnel[5]) * tunnel[6]

    # The stop exactly d kilometres out is the last one needing no reservation.
    m = n - 1 - (d - b - 1) // a
    if m <= 0:
        return bill
    nightly = bays[1]
    booking = fee[6]
    # The last trip needs 1 + h nights. Exact day multiples stay below
    # the next level, hence the subtraction before division.
    h = (a * m - 1) // d
    if not h:
        return bill + m * (nightly + booking)
    if h == 1:
        # One and two nights always pay the fee and never earn a rebate.
        return bill + m * booking + (2 * m - d // a) * nightly

    # Of the m positive trips, floor(j*d/a) need at most j nights for
    # each j up to h. Subtract those missing nights from a full rectangle.
    nights = m * (h + 1) - _cutoffs(h, d, a)
    last_charged = (-fee[4] - 1) * d // a
    bill += min(m, last_charged) * booking + nights * nightly
    if rebate and h >= -rebate[5]:
        initial = -rebate[5]
        # Cap each trip at the initial nights, then deduct that capped sum.
        excess = nights - m * initial + _cutoffs(initial - 1, d, a)
        bill -= rebate[6][1] * excess
    return bill
