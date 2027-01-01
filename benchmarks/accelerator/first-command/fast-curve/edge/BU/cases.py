"""JSON spellings of index, arithmetic and conditional tokens."""


def cases():
    # The six charges sum to 55 + 6*3 - 15 for x*x + (3-x).
    arithmetic = (
        br'[6,["\u002B",["\u002a","\u0078","\u0078"],'
        br'["\u002D",3,"\u0078"]]]'
    )

    # (x-2)(x-5) is nonpositive at 2 through 5, inclusive.
    # Those indices contribute -14 and the other four contribute 28.
    inclusive = (
        br'[8,["\u0069\u0066","\u003c\u003D",1,-7,10,'
        br'["\u002d",0,"\u0078"],7]]'
    )

    # Start from 0+...+6 = 21. Replace 4 by -4000000 at the double
    # root of (x-4)^2 and replace 2 by 11 in the other arm.
    isolated = (
        br'[7,["i\u0066","=\u003d",1,-8,16,["\u002A",-1000000,"\u0078"],'
        br'["\u0069f","\u0021=",0,1,-2,"\u0078",11]]]'
    )

    # The first three charges are 0, 2, 4. Next come -1, 100, 100
    # and finally 16 and 17. Both strict boundaries use the middle arm.
    nested = (
        br'[8, ["\u0069f","\u003C",0,1,-3,["\u002a",2,"\u0078"],'
        br'["i\u0066","\u003E",0,1,-5,["\u002b","\u0078",10],'
        br'["\u0069\u0066",">\u003d",0,1,-4,100,-1]]]]'
    )

    # The escaped plus is a binary operator missing its right operand.
    missing = br'[5,["\u002b","\u0078"]]'

    # The unselected literal exceeds the magnitude limit by one.
    excessive = br'[1,["\u0069\u0066","\u003e\u003d",0,0,1,"\u0078",-1000001]]'

    return (
        ("arithmetic", arithmetic, 58),
        ("inclusive", inclusive, 14),
        ("isolated", isolated, -3_999_974),
        ("nested", nested, 238),
        ("missing", missing, None),
        ("excessive", excessive, None),
    )
