"""Ferry charges from the extra sailings required after each full boat.

On the final day let T be the number of groups. For each j starting at one
with d*j < T, boat j leaves z = T-d*j groups waiting. Looking back a day
at a time, the positive counts for this boat are z, z-a, z-2*a, and so on.
The first day fits one boat, so this progression stays within the schedule.

Let r = (-z) % a. There are (z+r)/a positive counts, and their sum is
(z*(z+a) + r*(a-r))/(2*a). These count extra sailings and voucher units
respectively. The residue sequence has period one or three here.
We can sum both quantities directly without a general polynomial solver.
"""

from math import isqrt


def _sailings(days, origin, a, d, half, pad, correction):
    """All departures before the given day, including one per day."""
    last = origin + a * days
    q = (last - 1) // d
    return days + (q * (last + pad - half * (q + 1)) + correction[q % 3]) // a


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, (_, departures, vouchers), crew = expr
    _, _, _, _, v, w, peak, normal = departures[1]
    origin = b - d + 1 - a
    last = origin + a * n
    # Before the earliest peak, up to two boats fit the regular schedule.
    # Only the passengers left by the first boat can earn vouchers here.
    if n <= 14 and last <= 2 * d:
        over = last - d
        if over <= 0:
            return normal * n
        days = (over + a - 1) // a
        waits = days * (2 * over - a * (days - 1)) // 2
        return normal * (n + days) + vouchers[1] * waits

    half = d // 2
    q = (last - 1) // d
    # For boat numbers 1 through k, sum r as
    # k*pad + correction[k % 3]. Every prefix ends at the same T modulo a.
    if d % a == 0:
        pad = (-last) % a
        correction = (0, 0, 0)
        adjustment = 0
        residual = q * pad * (a - pad)
    else:
        # Capacity is even and growth is 1, 2 or 3. Here a must be 3.
        # Every three boats permute 0, 1, 2. Their r*(3-r) sum is 4.
        pad = 1
        first = (d - last) % 3
        third = (-last) % 3
        correction = (0, first - 1, 1 - third)
        cycles, tail = divmod(q, 3)
        adjustment = correction[tail]
        residual = 4 * cycles + (0, first * (3 - first), 4 - third * (3 - third))[tail]

    # The q positive z values have mean m and variance d^2*(q^2-1)/12.
    m = last - half * (q + 1)
    boats = n + (q * (m + pad) + adjustment) // a
    spread = half * half * (q * q - 1)
    waits = (q * (3 * m * (m + a) + spread) + 3 * residual) // (6 * a)
    cost = normal * boats + vouchers[1] * waits

    if n > 14:
        width = isqrt(v * v - 4 * w)
        start = (-v - width) // 2
        if n > start:
            stop = start + width + 1
            through = boats
            if n > stop:
                through = _sailings(stop, origin, a, d, half, pad, correction)
            before = _sailings(start, origin, a, d, half, pad, correction)
            cost += (peak - normal) * (through - before)

    regular = -crew[5]
    if q >= regular:
        # Truncate the extra-sailing sum at the last regular departure.
        k = regular - 1
        covered = n + (k * (last + pad - half * regular) + correction[k % 3]) // a
        _, overtime, late = crew[6]
        cost += overtime[1] * (boats - covered)
        if late and q >= -late[5]:
            excess = last + d * late[5]
            cost += late[6] * ((excess + a - 1) // a)
    return cost
