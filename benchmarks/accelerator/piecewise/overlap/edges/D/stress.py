"""Products of rates for two disjoint interior windows."""


def cases():
    # The first window includes both roots and the second excludes both.
    # Outside both the rate is 6. It changes to -14 or 33 inside one.
    n = 10**9
    a, b = 100_000_000, 300_000_000
    c, d = 600_000_000, 900_000_000
    first = ("if", "<=", 1, -a-b, a*b, -7, 3)
    second = ("if", ">", -1, c+d, -c*d, 11, 2)
    total = 6*n - 20*(b-a+1) + 27*(d-c-1)
    separated = ("separated", n, ("*", first, second), total)

    # The later window comes first in the product. Only the earlier
    # window owns k. The two windows contain 16 and 30 indices.
    n = 10**15
    k = n - 32
    late = ("if", ">", -1, 2*k+17, -k*(k+17), 17, -1_000_000)
    early = ("if", "<=", 1, 29-2*k, k*(k-29), -3, 1_000_000)
    total = (16*17 + 30*3)*10**6 - (n-46)*10**12
    touching = ("touching", n, ("*", late, early), total)

    # Both middle windows select the false branch. The first is only p.
    # Adding one to the scaled product leaves b and c outside the second
    # window, but every integer strictly between them has negative sign.
    n = 10**9 + 1
    m, p = 10**12, 450_000_000
    b, c = p + 1, p + 30_000_001
    point = ("if", ">", m, -2*m*p, m*p*p-1, 7, -1_000_000)
    band = ("if", ">=", m, -m*(b+c), m*b*c+1, 13, 2)
    size = c-b-1
    total = 91*(n-1-size) - 13_000_000 + 14*size
    narrow = ("narrow", n, ("*", point, band), total)

    return separated, touching, narrow
