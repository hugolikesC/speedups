"""Exact aggregate controls with shared range bounds."""


def _kits():
    total = 0
    for a in range(4):
        for b in range(a + 2):
            for c in range(a + b + 1):
                prefix = (a + 1) * (b + 1) * (c + 1)
                for d in range(b + c + 2):
                    choices = a + d
                    total += prefix * (d + 1) * (choices * (choices + 1) // 2)
    return total


def _depot(rebate):
    total = 0
    for b in range(4):
        for a in range(3):
            for c in range(2*b + a + 1):
                count = 3*a + 2*c + 2
                # Twice the mean of c-d is 2*c-(count-1).
                total += (a - b + rebate) * count * (2*c - count + 1) // 2
    return total


def _shifts(rate, load):
    total = 0
    for v in range(5):
        for u in range(4):
            count = 8*u + 3*v + 1
            total += rate * (u - v) * count + load * count * (count - 1) // 2
    return total


def cases():
    n = 10**15
    base, credit, rebate = 3, -7, 117
    # A fixed i contributes i(i+1)(7i+9*base-4)/6 after summing over j.
    batch = n * (n*n - 1) * (7*n + 12*base - 10) // 24
    # At fixed i,j the x-y terms cancel. The multiplicity is the
    # cube of 8(i+j+1), summed over a square of side n.
    transfers = credit * 512 * n**3 * (3*n*n - 1) // 2
    # The two priority classes have lengths n and n+8.
    penalty = ((n - 1)*n*(n + 1) + (n + 6)*(n + 7)*(n + 8)) // 3
    penalty -= (2*n + 8) * rebate
    return (
        (
            "batch-work",
            "sum(k+base for i in range(n) for j in range(i+1) for k in range(i+j))",
            {"base": base, "n": n},
            batch,
        ),
        (
            "transfer-credit",
            "sum(x-y+credit for i in range(n) for j in range(n) for x in range(8*i+8*j+8) "
            "for y in range(8*j+8*i+8) for z in range(x+y+1))",
            {"n": n, "credit": credit},
            transfers,
        ),
        (
            "kit-counts",
            "sum((a+1)*(b+1)*(c+1)*(d+1)*(e+1) for a in range(4) for b in range(a+2) "
            "for c in range(a+b+1) for d in range(b+c+2) for e in range(a+d))",
            {},
            _kits(),
        ),
        (
            "depot-delta",
            "sum((c-d)*(-2+a-b) for a in range(3) for b in range(4) "
            "for c in range(2*b+a+1) for d in range(3*a+2*c+2))",
            {},
            _depot(-2),
        ),
        (
            "shift-cost",
            "sum((u-v)*rate+t*load for u in range(4) for v in range(5) "
            "for t in range(8*u+3*v+1))",
            {"rate": -1000000, "load": 999999},
            _shifts(-1000000, 999999),
        ),
        (
            "empty-bins",
            "sum((z+1)*(w+1) for x in range(7) for y in range(x+1) "
            "for z in range(x+y) for w in range(0))",
            {},
            0,
        ),
        (
            "queue-penalty",
            "sum((j-i)*(j-i+1)-rebate for i in range(2) for j in range(pad+8*i))",
            {"pad": n, "rebate": rebate},
            penalty,
        ),
        (
            "palette-count",
            "sum((p+1)*(p+1)*(p+1)*(p+1)*(p+1)*(p+1)*(p+1)*(p+1)*(p+1) for p in range(8))",
            {},
            sum(width**9 for width in range(1, 9)),
        ),
    )
