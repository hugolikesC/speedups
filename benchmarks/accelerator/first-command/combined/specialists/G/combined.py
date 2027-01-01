"""Exact press and postage costs for a publisher."""

from math import isqrt


def solve_curve(data):
    """Price every volume digitally, then deduct the offset savings."""
    n, (_, _, a, b, c, digital, _) = data
    if not n:
        return 0
    # The digital quote is price * ((copies + growth*x) * (sections + x)).
    _, price, (_, run, size) = digital
    copies, growth, sections = run[1], run[2][1], size[1]
    sx = n*(n-1)//2
    sx2 = sx*(2*n-1)//3
    bill = price * (copies*sections*n + (copies + growth*sections)*sx + growth*sx2)

    # Digital minus offset has a > 0 and c < 0 since the initial saving
    # per section is at most 21*150 < 3300. Keep ties on the digital press.
    cut = 1 + (isqrt(b*b - 4*a*c) - b)//(2*a)
    if n <= cut:
        return bill
    before = cut*(cut-1)//2
    saving = a*(sx2 - before*(2*cut-1)//3) + b*(sx - before) + c*(n - cut)
    return bill - saving


def solve_rounded(data):
    """Sum a linear subscriber count times a fee per started weight band."""
    n, a, b, d, c = data
    sx = n*(n-1)//2
    total = c[0]*n + c[1]*sx
    # Only y and x*y remain. Missing prefixes can also introduce C(y,2).
    # Each iteration adds the pending sum of (p+q*x)*y + r*C(y,2).
    p, q, r = c[2], c[4], 0
    while n:
        m, a = divmod(a, d)
        k, b = divmod(b, d)
        h = (a*(n-1) + b)//d

        # First give every issue the maximum residual h. For v=m*x+k+h,
        # sum C(v,2) using v*(v-1) = m*x*v + (k+h-1)*v.
        w = k + h
        sv = m*sx + w*n
        sxv = (m*(2*n-1) + 3*w)*sx//3
        total += p*sv + q*sxv + r*((m*sxv + (w-1)*sv)//2)
        if not h:
            break

        # Band i+1 is missing on a prefix L = ceil((d*(i+1)-b)/a).
        # Subtract (p+r*k+r*i)*L + (q+r*m)*C(L,2) over 0 <= i < h.
        # The new index is i and the new rounded value is L, with 0 < a < d.
        p, q, r = -p-r*k, -r, -q-r*m
        n, a, b, d = h, d, d-b+a-1, a
        sx = n*(n-1)//2
    return total
