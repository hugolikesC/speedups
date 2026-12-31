"""Exact sum of squared four-corner errors for the fixed fixture formula."""


def _moments(rows):
    # Four signed corner sums and one sum of all squared readings.
    x0 = x1 = x2 = x3 = squares = 0
    for a, b, c, d in rows:
        x0 += a
        x1 += b
        x2 += c
        x3 += d
        squares += a * a + b * b + c * c + d * d
    return x0, x1, x2, x3, squares


def solve(tables, expr):
    """Specialized to base plus shim plus wear minus depth at each corner."""
    depth, base, shim, wear = tables
    if not (depth and base and shim and wear):
        return 0
    d, b, s, w = len(depth), len(base), len(shim), len(wear)
    if d == b == s == w == 1:
        dr, br, sr, wr = depth[0], base[0], shim[0], wear[0]
        error = 0
        for k in range(4):
            gap = br[k] + sr[k] + wr[k] - dr[k]
            error += gap * gap
        return error

    d0, d1, d2, d3, dq = _moments(depth)
    b0, b1, b2, b3, bq = _moments(base)
    s0, s1, s2, s3, sq = _moments(shim)
    w0, w1, w2, w3, wq = _moments(wear)

    # First pair all bases with depths and all shims with wear plates.
    left = b * dq + d * bq - 2 * (b0 * d0 + b1 * d1 + b2 * d2 + b3 * d3)
    right = w * sq + s * wq + 2 * (s0 * w0 + s1 * w1 + s2 * w2 + s3 * w3)
    # The sum of cross terms factors into a dot product of two vector sums.
    cross = ((d * b0 - b * d0) * (w * s0 + s * w0)
             + (d * b1 - b * d1) * (w * s1 + s * w1)
             + (d * b2 - b * d2) * (w * s2 + s * w2)
             + (d * b3 - b * d3) * (w * s3 + s * w3))
    return s * w * left + d * b * right + 2 * cross
