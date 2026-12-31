"""Short rising intervals in otherwise steady or decreasing integer costs."""


def _offset(trillions, shift=0):
    anchor = ("*", trillions, ("*", 1_000_000, 1_000_000))
    local = ("-", "x", anchor)
    return ("+", local, shift) if shift else local


def cases():
    n = 10**15

    # Three final charges with local indices 0, 1, 2.
    final = ("if", "<", 1, 4-2*n, (n-4)*n,
             ("+", 19, ("*", 5, _offset(1000, 3))), 19)

    # A four-step transition from a negative plateau to a positive plateau.
    m = n // 2
    rising = ("+", -8, ("*", 4, _offset(500)))
    bridge = ("if", "<=", 0, 1, -m, -8, ("if", ">=", 0, 1, -m-4, 8, rising))

    # The rational thresholds just include both endpoints of the ramp.
    k, scale = n-9, n+1
    bounded = ("if", "<", 0, scale, -scale*(k+3)-1,
               ("+", 3, ("*", 4, _offset(1000, 9))), 0)
    close = ("if", ">", 0, scale, 1-scale*k, bounded, 0)

    peak = 900 * 10**12
    d = _offset(900)
    dome = ("if", ">=", -1, 2*peak, 9-peak*peak, ("-", 10, ("*", d, d)), 0)

    start = 600 * 10**12
    u = _offset(600)
    count = ("if", "<=", 1, -2*start-4, start*(start+4), ("+", u, 1), 0)
    rate = ("if", ">=", -1, 2*start+7, -(start+2)*(start+5), ("-", 9, u), 2)

    origin = n - 12
    v = _offset(1000, 12)
    square = ("*", v, v)
    fourth = ("*", square, square)
    steep = ("if", "<", 1, -2*origin-4, origin*(origin+4), ("*", fourth, fourth), 0)

    pivot = 200 * 10**12
    reverse = ("if", ">", -1, 2*pivot+5, -pivot*(pivot+5),
               _offset(400), ("-", 0, "x"))
    length = n - 8
    opening = ("if", "<=", 1, -9, 0, ("+", 5, ("*", 2, "x")), -1)

    return (
        ("final", n, final, 19*n + 15),
        ("bridge", n-1, bridge, -8*(m+1) + 8*(n-1-m-4)),
        ("close", n-2, close, 3 + 7 + 11 + 15),
        ("dome", n-3, dome, 1 + 6 + 9 + 10 + 9 + 6 + 1),
        ("product", n-4, ("*", count, rate), 2 + 4 + 21 + 24 + 25),
        ("steep", n-7, steep, 1 + 2**8 + 3**8),
        ("reverse", length, reverse, -length*(length-1)//2 + 20),
        ("opening", 1, opening, 5),
    )
