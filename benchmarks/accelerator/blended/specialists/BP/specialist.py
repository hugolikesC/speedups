"""Festival trolley travel by the first row needing each additional table.

Start with the final row's table count everywhere. An extra table first
needed at row t was overcounted on exactly the first t rows. The sequence
of first rows advances by a fixed amount every a/gcd(a,d) tables. There
are at most nine distinct positions in a period for this application.
"""

from math import gcd, isqrt


def _prefix(k, cuts, period, advance):
    """Total number of absent places for the first k additional tables."""
    if k <= period:
        return cuts[k]
    if period == 1:
        return k * (2 * cuts[1] + advance * (k - 1)) // 2
    blocks, tail = divmod(k, period)
    return (blocks * cuts[period] + cuts[tail]
            + advance * blocks * (k + tail - period) // 2)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, to_rows, paths = expr[1][2]
    _, approach, bypass = to_rows[2]
    depot, row_pitch = approach[1], approach[2][1]
    pitch = expr[2][1]
    initial, phase = divmod(b, d)
    if n == 1:
        # The stage starts after row zero and both paths are farther out.
        return initial * (2 * depot + pitch * (initial - 1))

    extra = (a * (n - 1) + phase) // d
    final = initial + extra
    distance = n * final * (2 * depot + row_pitch * (n - 1) + pitch * (final - 1))
    centre = -bypass[4] // 2
    radius = isqrt(centre * centre - bypass[5])
    left, right = centre - radius, min(n, centre + radius + 1)
    if not extra:
        return distance + 2 * bypass[6] * initial * max(0, right - left)

    # For additional table j (starting at one), sum the overcounted
    # round trips as t * (base + 2*pitch*j + row_pitch*t).
    base = 2 * depot + 2 * pitch * (initial - 1) - row_pitch
    if extra <= 2:
        # No path can be crossed yet. Count detours as each table appears.
        trips = initial * max(0, right - left)
        for j in range(1, extra + 1):
            t = (d * j - phase + a - 1) // a
            distance -= t * (base + 2 * pitch * j + row_pitch * t)
            trips += max(0, right - max(left, t))
        return distance + 2 * bypass[6] * trips

    if d % a == 0:
        # Uniformly spaced jumps. With k = j-1, t = first + advance*k.
        period, advance = 1, d // a
        first = (d - phase + a - 1) // a
        cuts = (0, first)
        linear = extra * (extra - 1) // 2
        missing = extra * first + advance * linear
        weighted = first * linear + advance * linear * (2 * extra - 1) // 3
        cost = ((base + 2 * pitch + row_pitch * first) * missing
                + (2 * pitch + row_pitch * advance) * weighted)
    else:
        g = gcd(a, d)
        period, advance = a // g, d // g
        blocks, tail = divmod(extra, period)
        cuts = [0]
        missing = cost = tail_cost = 0
        for j in range(1, min(extra, period) + 1):
            t = (d * j - phase + a - 1) // a
            missing += t
            cuts.append(missing)
            cost += t * (base + 2 * pitch * j + row_pitch * t)
            if j == tail:
                tail_cost = cost

        if extra > period:
            # In block k substitute j+k*period and t+k*advance. The cost
            # is quadratic in k. Aggregate complete blocks and the final tail.
            linear = blocks * (blocks - 1) // 2
            square = linear * (2 * blocks - 1) // 3
            span = pitch * period
            drift = row_pitch * advance
            weighted = linear * missing + blocks * cuts[tail]
            steps = period * linear + tail * blocks
            squared_steps = period * square + tail * blocks * blocks
            cost = (blocks * cost + tail_cost + 2 * (span + drift) * weighted
                    + advance * (steps * (base + pitch) + period * linear * span
                                 + tail * tail * blocks * pitch
                                 + (2 * span + drift) * squared_steps))
            missing = blocks * missing + cuts[tail] + advance * steps
    distance -= cost

    # Each stage row adds a detour for every table actually delivered.
    if left < right:
        hi = (a * (right - 1) + phase) // d
        lo = (a * (left - 1) + phase) // d
        trips = (initial + hi) * right - (initial + lo) * left
        if hi != lo:
            trips -= missing if hi == extra else _prefix(hi, cuts, period, advance)
            if lo:
                trips += _prefix(lo, cuts, period, advance)
        distance += 2 * bypass[6] * trips

    # Only table positions strictly beyond a path incur its extra width.
    for path in paths[1:] if paths[0] == "+" else (paths,):
        near = -path[5] - initial
        if near >= extra:
            break
        trips = n * (extra - near) - missing + _prefix(near, cuts, period, advance)
        distance += 2 * path[6][1] * trips
    return distance
