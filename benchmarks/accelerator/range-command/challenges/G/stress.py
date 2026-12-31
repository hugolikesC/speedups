"""Fixed controls for very unequal loop widths."""


def _triangle(n):
    return n * (n + 1) // 2


def cases():
    n = 10**15
    eighth = (10*n**9 - 45*n**8 + 60*n**7 - 42*n**5 + 20*n**3 - 3*n) // 90
    # The long axis is b. For each fixed short-axis tuple, e-b ranges
    # from -b to s. Accumulate the two signed triangular sums separately.
    offsets = 0
    for a in range(2):
        for c in range(3):
            for d in range(2):
                s = 2*a + 3*c + d
                displacement = n * _triangle(s) - (n-1)*n*(n+1)//6
                count = _triangle(n) + n*s
                offsets += 5*displacement + 13*(c+1)*count

    # Independent tiny enumerations use one-based coordinates and a
    # different visit order from their corresponding source expressions.
    racks = sum(114 - slot*level for level in range(1, 5) for slot in range(1, 62))
    trim = sum(
        length*error*error - 2
        for error in (0, 1, 0, -1)
        for length in range(1, 38)
    )
    return (
        (
            "rack-travel",
            "sum((i+1)*stride+j*cross for i in range(length) for j in range(2))",
            {"length": n, "stride": 7, "cross": 13},
            7*n*(n+1) + 13*n,
        ),
        (
            "strip-balance",
            "sum((i-1)*(j+1)*(j+1)-loss for i in range(3) for j in range(span))",
            {"span": n-1, "loss": 11},
            -33*(n-1),
        ),
        (
            "sensor-moment",
            "sum((i-j)*(i-j)*(i-j)*(i-j)*(i-j)*(i-j)*(i-j)*(i-j)"
            " for i in range(length) for j in range(1))",
            {"length": n},
            eighth,
        ),
        (
            "bundle-rebate",
            "sum(-7*(a+1)*(b+1)*(c+1)*(d+1)*(e+1) for a in range(2)"
            " for b in range(bundles) for c in range(3) for d in range(1) for e in range(5))",
            {"bundles": n-37},
            -7 * 3 * _triangle(n-37) * 6 * 15,
        ),
        (
            "lane-offset",
            "sum((e-b)*unit+fee*(c+1) for a in range(2) for b in range(span)"
            " for c in range(3) for d in range(2) for e in range(2*a+b+3*c+d+1))",
            {"span": n, "unit": 5, "fee": 13},
            offsets,
        ),
        (
            "closed-dock",
            "sum((i+1)*(j+1)*(k+1)*(m+1) for i in range(1000000000000000)"
            " for j in range(1) for k in range(8*j) for m in range(width))",
            {"width": n-1},
            0,
        ),
        (
            "short-racks",
            "sum((i+1)*fee-(j+1)*(k+1) for i in range(2) for j in range(61) for k in range(4*i))",
            {"fee": 57},
            racks,
        ),
        (
            "trim-waste",
            "sum((i+1)*(j-k)*(j-k)-2 for i in range(37) for j in range(2) for k in range(1+2*j))",
            {},
            trim,
        ),
    )
