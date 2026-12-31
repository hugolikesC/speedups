"""Three signed charge products with two interior sign changes each."""


def cases():
    # The first price flips at a and the second strictly after b-1.
    # The three contributions reduce to 50*a - 35*n + 336 = -14.
    n = 10**15
    a, b = 7 * 10**14 - 7, n - 3
    balance = ("*", ("if", ">=", 1, 0, -a*a, -7, 3),
               ("if", "<", -1, 0, (b-1)**2, -11, 5))
    net = 15*a - 35*(b-a) + 77*(n-b)

    # The repeated root k reverses just one payment. The old rate
    # still applies at k, leaving k-1 net positive units at that rate.
    m = 1_000_000_019
    k = m // 2
    notch = ("*", ("if", "==", -1, 2*k, -k*k, -1_000_000, 1_000_000),
             ("if", "<=", 0, 1, -k, 999_999, 7))
    payments = 1_000_000 * (999_999*(k-1) + 7*(m-k-1))

    # Half-integer roots enclose [left, mid). Inclusive integer roots
    # cover [mid, right). Both signs switch at mid, keeping the product
    # negative but changing its value from -8 to -15.
    size = 10**12 + 39
    left, mid, right = size // 5, size // 2, 4 * size // 5
    u, v = 2*left - 1, 2*mid - 1
    handoff = ("*", ("if", "<", 4, -2*(u+v), u*v, -4, 3),
               ("if", ">=", -1, mid+right-1, -mid*(right-1), -5, 2))
    cost = 6*(left + size-right) - 8*(mid-left) - 15*(right-mid)

    return (
        ("balance", n, balance, net),
        ("notch", m, notch, payments),
        ("handoff", size, handoff, cost),
    )
