"""Exact cubic totals by transposing the coefficients of occupied strips."""


def _linear(n, a, b, d):
    # Reflect both axes when counting the points below a normalized line.
    total = 0
    while n:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * v + u * (n * (n - 1) // 2)
        n, b = divmod(a * n + b, d)
        a, d = d, a
    return total


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, cx, cy, cxx, cxy, cyy, cxxx, cxxy, cxyy, cyyy = c
    if n == 1:
        y = b // d
        return c0 + y * (cy + y * (cyy + y * cyyy))

    # Pure x terms never enter a recursive strip.
    tri = n * (n - 1) // 2
    total = c0 * n + cx * tri
    if cxx:
        total += cxx * (tri * (2 * n - 1) // 3)
    if cxxx:
        total += cxxx * tri * tri
    if not (cxy or cyy or cxxy or cxyy or cyyy):
        return total + cy * _linear(n, a, b, d) if cy else total

    # Write Bi(t) for the polynomial binomial(t,i), even for negative t.
    # The remaining integrand is
    # (p + q*x + s*B2(x))*y + (r + t*x)*B2(y) + w*B3(y).
    p = cy + cyy + cyyy
    q = cxy + cxxy + cxyy
    r = 2 * cyy + 6 * cyyy
    s, t, w = 2 * cxxy, 2 * cxyy, 6 * cyyy
    positive = True
    while True:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d

        # Charge the top line Y=u*x+v+h. Fi sums Bi(x)*Y, Gi sums
        # Bi(x)*B2(Y). Compute higher moments only where coefficients need them.
        k = v + h
        f0 = n * k + tri * u
        part = p * f0
        if q or r or t or w:
            f1 = tri * (3 * k + (2 * n - 1) * u) // 3
            part += q * f1
            if r or w:
                g0 = (u * f1 + (k - 1) * f0) // 2
                part += r * g0
        if s or t or w:
            f2 = tri * (n - 2) * (4 * k + (3 * n - 1) * u) // 12
            part += s * f2
            if t or w:
                g1 = u * f2 + (u + k - 1) * f1 // 2
                part += t * g1
                if w:
                    part += w * ((u * g1 + (k - 2) * g0) // 3)
        total += part if positive else -part
        if not h:
            return total

        # Substitute y=u*x+v+z. Only positive powers of z survive
        # subtraction from the top line. Apply lower degrees first.
        if r:
            p += r * v
            q += r * u
        if t:
            q += t * (u + v)
            s += 2 * t * u
        if w:
            p += w * v * (v - 1) // 2
            q += w * u * (u + 2 * v - 1) // 2
            r += w * v
            s += w * u * u
            t += w * u

        # Strip j starts at L(j) = floor((d*j + d-b+a-1)/a).
        # Bi(x)*Bk(z) loses B_{k-1}(j)*B_{i+1}(L(j)).
        # At height one only j=0 survives, so sum its prefix directly.
        if h == 1:
            length = (d - b + a - 1) // a
            pairs = length * (length - 1) // 2
            missing = p * length + q * pairs + s * (pairs * (length - 2) // 3)
            return total - missing if positive else total + missing

        # Transposition swaps two coefficient pairs. B2(j) vanishes
        # throughout a child of length two.
        q, r = r, q
        s, w = (w if h > 2 else 0), s
        positive = not positive
        n, a, b, d = h, d, d - b + a - 1, a
        tri = n * (n - 1) // 2
