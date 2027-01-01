"""Negative slopes just above and below whole multiples of the divisor."""


def cases():
    limit = 10**15
    cap = 10**6
    mixed = (cap, -cap, 31, -87, cap, -cap, 41, -cap, cap, -999983)
    linear = (0, 0, -cap, 0, 0, 0, 0, 0, 0, 0)
    second = (0, 0, 19, 0, -cap, cap, 0, 0, 0, 0)
    cube = (0,) * 6 + (1, 3, 3, 1)
    scaled = (0,) * 6 + (cap, 30000, 300, 1)

    def near(n, d, k, shift, b, c=mixed):
        return n, -k*d + shift, b, d, c

    tiny = 10**12
    stop = 1 << 20
    offset = 1 << 39
    last = limit - 1
    wide = limit - 20000
    carry = (1 << 64) - 18446 * last
    return (
        near(0, limit, 1, 1, -limit),
        near(1, 99991, 10**10, -1, -limit),
        # At x = 7 the numerator equals -4096*d or falls one below.
        near(8, tiny, 585, -1, -tiny + 7),
        near(8, tiny, 585, -1, -tiny + 6),
        near(8, tiny, 585, 1, -tiny - 7),
        near(8, tiny, 585, 1, -tiny - 8),
        # Enter and leave the short unweighted calculation at its caps.
        near(stop, 349525, 3, -1, -offset, linear),
        near(stop + 1, 349525, 3, -1, -offset, linear),
        near(stop, stop + 1, 1, 1, offset, linear),
        near(stop, stop + 1, 1, 1, offset + 1, linear),
        near(stop, stop, 1, -1, -offset, linear),
        near(stop, stop, 1, 1, -offset, linear),
        # The first nonzero (x+y)^3 appears at x = last.
        near(last, last, 1, -1, last - 1, cube),
        near(limit, last, 1, -1, last - 1, cube),
        near(last, last, 1, 1, 0, cube),
        near(limit, last, 1, 1, 0, cube),
        # Cancel the integral trend with (100*x+y)^3.
        near(limit, 10**13 - 1, 100, -1, -limit, scaled),
        near(limit, 10**13 - 1, 100, 1, -limit, scaled),
        near(limit, 99991, 10**10, -1, limit, second),
        near(limit, 99991, 10**10, 1, -limit),
        # The residual numerator reaches 2^64-1 and 2^64 from both sides.
        near(limit, wide, 1, -18446, wide - carry),
        near(limit, wide, 1, -18446, wide - carry - 1),
        near(limit, wide, 1, 18446, carry - 1),
        near(limit, wide, 1, 18446, carry),
    )
