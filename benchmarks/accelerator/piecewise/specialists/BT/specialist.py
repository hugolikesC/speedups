"""Count staffed ticket windows across a symmetric demand peak."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0

    _, windows, fee = expr
    lower = windows[6]
    rush, busy, quiet = windows[5], lower[5], lower[6]
    busy_add = busy - quiet
    rush_add = rush - busy

    # With s = n-1, -x*x + s*x + c >= 0 iff (2*x-s)^2 <= s*s + 4*c.
    # Each tier occupies [start, n-start), including any exact roots.
    square = windows[3] * windows[3]
    busy_start = (n - isqrt(square + 4 * lower[4])) // 2
    rush_start = (n - isqrt(square + 4 * windows[4])) // 2

    # Count from full staffing and remove the missing increments at both ends.
    staffed = n * rush - 2 * (busy_start * busy_add + rush_start * rush_add)

    # The price changes in the second half. Each added tier covers just
    # the part of the evening that remains after its right margin.
    evening = n + fee[4]
    premium = evening * quiet
    if evening > busy_start:
        premium += (evening - busy_start) * busy_add
        if evening > rush_start:
            premium += (evening - rush_start) * rush_add
    return staffed * fee[5] + premium * (fee[6] - fee[5])
