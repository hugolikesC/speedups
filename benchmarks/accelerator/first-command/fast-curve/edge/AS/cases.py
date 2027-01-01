"""Check both endpoints of the signed integer leaf range."""


def cases():
    # A constant contributes its value once per index.
    upper = b'[3,1000000]'
    lower = b' [1000000000000000,\t-1000000 ]\r\n'

    # The larger coefficient limit permits 1000001*(x-1)*(x-2).
    # Two roots contribute -1000000 each. The other three contribute +1000000 each.
    roots = b'[5,["if","==",1000001,-3000003,2000002,-1000000,1000000]]'

    # The first factor is two million. The second sums to four million plus six.
    product = b'[4,["*",["-",1000000,-1000000],["+",1000000,"x"]]]'

    # Both near misses exceed the leaf limit by one. The last leaf must
    # be checked even though the only index selects the other branch.
    above = b'[3,1000001]'
    below = b'[1,["if","==",0,1,0,1000000,-1000001]]'

    return (("upper", upper, 3_000_000),
            ("lower", lower, -(10**21)),
            ("roots", roots, 1_000_000),
            ("product", product, 2_000_000 * 4_000_006),
            ("above", above, None),
            ("below", below, None))
