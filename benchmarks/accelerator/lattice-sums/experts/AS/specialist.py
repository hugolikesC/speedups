"""Total the token's snap distances on the generated puzzle schedules.

Let A = step*x + start, u be the tile size, y the token's tile and z the
ghost's. The charge on disagreement is R = A - u*y. Before the separation
reaches a tile, z-y is either zero or the sign s of the ghost's lead.
For H(t) = t*(A - (u//2)*t), subtraction gives

    H(z) - H(y) = (z-y)*R - (u//2)*(z-y)**2.

Consequently s*(H(z)-H(y)) + (u//2)*(z-y) is exactly the charge, even
on a tie. Only two quadratic floor sums are needed for a fixed sign.
When the lead changes sign only the H term needs a prefix correction.
"""


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, u = left
    p, q, fine = right
    if n == 1:
        return b % u if b // u != q // fine else 0

    # Both motions consist of k eighths per turn plus a small drift.
    # If neither drift crosses an eighth boundary, the floor comparison
    # depends only on x mod 8. The token remainder still changes each turn.
    eighth = u // 8
    if n <= eighth:
        k = (a + eighth // 2) // eighth
        step = a - k * eighth
        base, phase = divmod(b, eighth)
        grid = fine // 8
        other, offset = divmod(q, grid)
        if (0 <= phase + step * (n-1) < eighth
                and 0 <= offset + (p - k * grid) * (n-1) < grid):
            # j = (k*x + base) mod 8. The ghost's tile differs iff
            # j + other - base lies outside [0,8). The initial lead
            # is at most 4.5 eighths, hence at most five such classes.
            gap = other - base
            lo, hi = (8-gap, 8) if gap > 0 else (0, -gap)
            score = 0
            for j in range(lo, hi):
                first = ((j-base) * k) & 7  # odd k is its own inverse mod 8
                count = (n + 7 - first) // 8
                score += count * (phase + j*eighth + step*(first + 4*(count-1)))
            return score

    # In fine units the signed separation is side*(lead - drift*x).
    # Both magnitudes are positive. A tie at the crossing costs zero.
    scale = fine // u
    gap = q - b*scale
    side = 1 if gap > 0 else -1
    lead = side * gap
    drift = side * (a*scale - p)
    cross = (lead - 1) // drift + 1
    half = u // 2
    if n <= cross:
        c = (0, 0, half + side*b, 0, side*a, -side*half, 0, 0, 0, 0)
        return cubic(n, p, q, fine, c) - cubic(n, a, b, u, c)

    # Use the later sign over the entire close prefix. Reverse just its
    # signed H contribution on [0,cross), without shifting either line.
    apart = (lead + fine - 1) // drift + 1
    stop = min(n, apart)
    c = (0, 0, half - side*b, 0, -side*a, side*half, 0, 0, 0, 0)
    h = (0, 0, b, 0, a, -half, 0, 0, 0, 0)
    score = cubic(stop, p, q, fine, c) - cubic(stop, a, b, u, c)
    score += 2*side * (cubic(cross, p, q, fine, h) - cubic(cross, a, b, u, h))

    # From apart onwards every turn snaps. An odd step permutes the
    # residues modulo a power of two, so a full cycle sums to u*(u-1)/2.
    if n > apart:
        cycles, tail = divmod(n - apart, u)
        score += cycles * half * (u-1)
        if tail:
            start = (b + a*apart) % u
            score += cubic(tail, a, start, u, (start, a, -u, 0, 0, 0, 0, 0, 0, 0))
    return score
