"""Escaped comparisons at exact integer roots in JSON formula files."""


def cases():
    limit = 10**30

    # (x-2)(x-5) includes both roots. Sum 12 through 15 less four threes.
    inclusive = br'[8, ["if", "\u003C\u003d", 1, -7, 10, ["+", "x", 10], -3]]'

    # (limit/4)(x-2)^2 vanishes only at 2, earning 34 less eight ones.
    double = br'[9,["if","=\u003D",%d,%d,%d,["*",17,"x"],-1]]' % (
        limit // 4, -limit, limit
    )

    # Neither strict comparison accepts 3. The total is 3*5 - 7 + 3*9.
    strict = br'[7,["if","\u003c",0,1,-3,5,["if","\u003E",0,1,-3,9,-7]]]'

    # -(x-3)(x-6) gives two ties at 44, two interiors at 12 and six at -6.
    product = (
        br'[10,["*",["if",">\u003d",-1,9,-18,4,-2],'
        br'["if","\u0021\u003D",-1,9,-18,3,11]]]'
    )

    # The leading coefficient exceeds the cap by one. The other request
    # omits the false branch needed at the repeated root 3.
    excess = br'[8,["if","\u003d\u003D",%d,0,0,9,0]]' % (limit + 1)
    missing = br'[7,["if","\u0021=",1,-6,9,2]]'
    return (
        ("inclusive", inclusive, 42),
        ("double", double, 26),
        ("strict", strict, 35),
        ("product", product, 76),
        ("excess", excess, None),
        ("missing", missing, None),
    )
