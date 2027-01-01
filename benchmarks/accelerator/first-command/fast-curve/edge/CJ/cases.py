"""Negative zero in lengths, charges and comparison coefficients."""


def cases():
    return (
        # The signed zero length leaves no positions to charge.
        ("empty", b'[-0, ["+", -0, 1000000]]\n', 0),

        # All coefficients vanish. Subtracting indices 0 through 3 gives -6.
        ("constant", b'[4,["if","==",-0,-0,-0,["-",-0,"x"],1234]]', -6),

        # The linear test 6 - 2*x <= 0 pays eleven at 3, 4 and 5.
        ("linear", b' [6,\r\n ["if","<=", -0, -2, 6, ["+", -0, 11], -0]]\t', 33),

        # At 0 and 5 replace the square by minus one million.
        # The remaining squares contribute 140 - 25.
        ("roots", b'[8,["if","==",1,-5,-0,["-",-0,1000000],'
                  b'["*","x",["-","x",-0]]]]', -1999885),

        # The literal exceeds the magnitude limit even on an empty range.
        ("excess", b'[-0, ["+", -0, -1000001]]\n', None),

        # An identically true condition still requires its false arm.
        ("missing", b'[4,["if","==",-0,-0,-0,-0]]', None),
    )
