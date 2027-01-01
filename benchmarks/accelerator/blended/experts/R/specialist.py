"""Sum squared camera heights with one short period and interval overlaps."""

from math import gcd, isqrt


def solve(n, a, b, d, expr, total):
    # Through index 8 even the lowest target is at least 7 dm high.
    # Only the overlap can apply, and it cannot end before index 9.
    if n <= 9:
        result = 0
        for x in range(n):
            height = b // d
            result += height * height
            if x >= 5:
                teams = expr[1][1]
                if (x + teams[4])*x + teams[5] <= 0:
                    result += height * height
            b += a
        return result

    # Advancing one period adds the integer step to every rounded height,
    # even below zero. The period is at most ten segments on this trail.
    g = gcd(a, d)
    period, step = d // g, a // g
    sums, squares = [0], [0]
    for i in range(period):
        height = (b + i*a) // d
        sums.append(sums[-1] + height)
        squares.append(squares[-1] + height*height)

    # Block j contributes squares[-1] + 2*j*step*sums[-1] + j*j*scale.
    # Combine the sums of j and j squared over q complete blocks.
    scale = period * step * step
    linear = 6 * step * sums[-1] - scale
    twice = 2 * scale

    def prefix(m):
        q, r = divmod(m, period)
        if not q:
            return squares[r]
        full = q*squares[-1] + q*(q-1)*(linear + twice*q)//6
        delta = q*step
        return full + squares[r] + delta*(2*sums[r] + r*delta)

    _, (_, teams, frames), _ = expr
    span = isqrt(teams[4]*teams[4] - 4*teams[5])
    start = (-teams[4] - span)//2
    stop = start + span + 1
    base = prefix(n)
    before = base if n <= start else prefix(start)
    after = base if n <= stop else prefix(stop)
    result = base + after - before

    # The shaded stretch starts below -9 dm at the earliest. At the last
    # possible overlap (segment 24) height is at least -8 dm, so shade
    # is disjoint from both the second team and the +/-6 dm maximum band.
    drop = -a
    if frames[3] == 0:
        shade = (b + d*frames[5])//drop + 1
        if shade < n:
            result += base - prefix(shade)
        frames = frames[7]

    # For any integer k, y < k iff b - drop*x < k*d. Enter at y < band+1
    # and leave at y < -band, keeping both endpoints of the band.
    band = isqrt(-frames[5])
    enter = (b - d*(band+1))//drop + 1
    if enter < n:
        leave = (b + d*band)//drop + 1
        low = prefix(enter)
        high = base if n <= leave else prefix(leave)
        # Nonnegative squared heights make prefix monotone. Intersecting
        # the prefix values gives the overlap weight without another sum.
        common = max(0, min(after, high) - max(before, low))
        result += (frames[6] - 1) * (high - low + common)
    return result
