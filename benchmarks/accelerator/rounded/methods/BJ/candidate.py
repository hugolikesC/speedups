"""Sum a cubic charge by counting signed, quadratically weighted strips."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, cx, cy, cxx, cxy, cyy, cxxx, cxxy, cxyy, cyyy = c
    if n == 1:
        y = b // d
        return c0 + y * (cy + y * (cyy + y * cyyy))

    # First sum P(x,0). The rest is a sum over 0 <= t < y of
    # P(x,t+1) - P(x,t), with reversed, negated strips when y < 0.
    last = n - 1
    sx = n * last // 2
    total = n * c0 + sx * (cx + sx * cxxx)
    if cxx:
        total += cxx * (sx * (2 * n - 1) // 3)

    cubic = cxxy or cxyy or cyyy
    if not (cubic or cxy or cyy):
        # Constant strip weight needs just an unweighted floor sum.
        if not cy:
            return total
        while True:
            q, a = divmod(a, d)
            r, b = divmod(b, d)
            reverse = a + a > d
            if reverse:
                q += 1
                a, b = d - a, d - 1 - b
            total += cy * (n * (q * last + 2 * r) // 2)
            if reverse:
                cy = -cy
            h, rem = divmod(a * last + b, d)
            if not h:
                return total
            if h == 1:
                return total + cy * (1 + rem // a)
            n, last, a, b, d = h, h - 1, d, rem + a, a

    # Strip weight p + px*x + pt*t + pxx*x*x + pxt*x*t + ptt*t*t.
    p, px, pt = cy + cyy + cyyy, cxy + cxyy, 2 * cyy + 3 * cyyy
    pxx, pxt, ptt = cxxy, 2 * cxyy, 3 * cyyy
    while True:
        q, a = divmod(a, d)
        r, b = divmod(b, d)
        # Write y = w +/- z, w = q*x+r. Complementing the residual
        # uses floor((d-1-u)/d) = -floor(u/d) on integer arguments.
        reverse = a + a > d
        if reverse:
            q += 1
            a, b = d - a, d - 1 - b

        # Sum the signed strips up to w. The first t moment in a
        # column is w*(w-1)/2, the second is that times (2*w-1)/3.
        if q or r:
            sxx = sx * (2 * n - 1) // 3
            count = q * sx + r * n
            xsum = q * sxx + r * sx
            tsum = (q * xsum + (r - 1) * count) // 2
            total += p * count + px * xsum + pt * tsum
            if cubic:
                xxsum = q * sx * sx + r * sxx
                twice_xt = q * xxsum + (r - 1) * xsum
                ttsum = (q * twice_xt + (2 * r - 1) * tsum) // 3
                total += pxx * xxsum + pxt * (twice_xt // 2) + ptt * ttsum

        h, rem = divmod(a * last + b, d)
        if not h:
            return total

        # Read residual strips from the top and columns from the right.
        # At row u in [0,h), v = last-x satisfies a*v <= d*u + rem.
        # Substitute x = last-v and t = top-q*v-u into the weight.
        # For a negative residual, t instead increases with u.
        top = q * last + r + (-h if reverse else h - 1)
        if cubic:
            dx, dt = pxx * last, ptt * top
            cross = pxt * top
            p += (px + dx + cross) * last + (pt + dt) * top
            next_px = -pt - pxt * last - 2 * dt
            px, pt = next_px, q * next_px - px - 2 * dx - cross
            pxx, pxt, ptt = ptt, pxt + 2 * q * ptt, pxx + q * (pxt + q * ptt)
        else:
            p += px * last + pt * top
            px, pt = -pt, -px - q * pt
        if reverse:
            # Reversed strips negate the weight and flip the u axis.
            p, pt, pxx, ptt = -p, -pt, -pxx, -ptt

        if h == 1:
            # Only u=0 remains, so only pure powers of v contribute.
            width = 1 + rem // a
            sv = width * (width - 1) // 2
            total += p * width + pt * sv
            if ptt:
                total += ptt * (sv * (2 * width - 1) // 3)
            return total
        n, last, a, b, d = h, h - 1, d, rem + a, a
        sx = n * last // 2
