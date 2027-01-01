"""Signed cubic totals with exact cancellation within rows and across rows."""


def cases():
    m = 10**6
    n = 10**15

    # (x-y-1) times (m*(x*x+y*y)+1). The first row contributes -1.
    # All subsequent rows have y=x-1 and contribute nothing.
    notch = (256, n - 1, 0, n, (-1, 1, -1, -m, 0, -m, m, -m, m, -m))

    # z=x+y is floor((2*(x-127)+3)/7). Reflecting x about 127
    # negates z, so the odd charge 333333*z**3 + m*z cancels in pairs.
    k = 333333
    mirror = (255, -5, -251, 7, (0, m, m, 0, 0, 0, k, 3*k, 3*k, k))

    # The offset g-1 is too small to raise floor(2*x/3) at any index.
    # Thus 2*x-3*y-1 cycles through -1, 1, 0. Its scaled cube sums
    # to zero per triple. Length 3*g+1 leaves one negative term.
    g = n // 3
    scale = 18518
    triples = (n, 2*g, g-1, 3*g,
               tuple(scale*t for t in (-1, 6, -9, -12, 36, -27, 8, -36, 54, -27)))

    # z=x+y is floor((x+1)/n), zero until the last row and then one.
    # The four extreme cubic terms in m*(x-y)*z*(z-1)+z cancel
    # against one another or the quadratic terms, leaving just z.
    last = (n, 1-n, 1, n, (0, 1, 1, -m, 0, m, m, m, -m, -m))

    return (("notch", notch, -1), ("mirror", mirror, 0),
            ("triples", triples, -scale), ("last", last, 1))
