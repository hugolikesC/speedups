"""Hand-derived affine rows for reads on either side of a swap."""


def cases():
    return (
        (
            "handover",
            "left, right = right, left\n"
            "left -= 2 * right",
            ("left", "right"),
            ((-2, 1, 0), (1, 0, 0)),
        ),
        (
            "swapback",
            "old, fresh = fresh, old\n"
            "delta += fresh - old\n"
            "fresh, old = old, fresh",
            ("old", "fresh", "delta"),
            ((1, 0, 0, 0), (0, 1, 0, 0), (1, -1, 1, 0)),
        ),
        (
            "rotation",
            "north, east, west = west, north, east\n"
            "balance += 5 * north - 3 * west + east\n"
            "west, east = east - north, west + north\n"
            "north = balance - east",
            ("west", "north", "east", "balance"),
            (
                (-1, 1, 0, 0, 0),
                (4, 1, -4, 1, 0),
                (1, 0, 1, 0, 0),
                (5, 1, -3, 1, 0),
            ),
        ),
        (
            "offsetswap",
            "width += 7\n"
            "height -= 3\n"
            "height, width = width + 4, height - 4\n"
            "trim = 2 * height + 3 * width\n"
            "width *= -2\n"
            "trim -= width",
            ("height", "width", "trim"),
            ((0, 1, 0, 11), (-2, 0, 0, 14), (5, 2, 0, -13)),
        ),
        (
            "forwarding",
            "units, reserve, billed = reserve, units, billed + units\n"
            "credit += units - reserve\n"
            "units, billed = billed, units\n"
            "credit -= billed",
            ("units", "reserve", "billed", "credit"),
            (
                (1, 0, 1, 0, 0),
                (1, 0, 0, 0, 0),
                (0, 1, 0, 0, 0),
                (-1, 0, 0, 1, 0),
            ),
        ),
        (
            "largecancel",
            "upper, lower = lower, upper\n"
            "delta = (1000000 * 37 + 1) * upper - 37 * (upper * 1000000) - 1000000 * lower\n"
            "lower, upper = -1000000, 1000000\n"
            "delta -= upper",
            ("upper", "lower", "delta"),
            (
                (0, 0, 0, 1_000_000),
                (0, 0, 0, -1_000_000),
                (-1_000_000, 1, 0, -1_000_000),
            ),
        ),
        (
            "similarlabels",
            "rack2,rack_2=rack_2,rack2\n"
            "rack,Rack=Rack,rack\n"
            "fee=2*rack2-rack_2\n"
            "rack_2+=rack\n"
            "net+=fee-Rack\n"
            "rack2*=3-5\n"
            "Rack,rack_2=rack_2,Rack\n"
            "net-=Rack+rack2",
            ("rack", "rack2", "rack_2", "Rack", "fee", "net"),
            (
                (0, 0, 0, 1, 0, 0, 0),
                (0, 0, -2, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 0, 0),
                (0, 1, 0, 1, 0, 0, 0),
                (0, -1, 2, 0, 0, 0, 0),
                (-1, -2, 4, -1, 0, 1, 0),
            ),
        ),
        (
            "fullwidth",
            "a,b,c,d,e,f,g,h,i,j = j,i,h,g,f,e,d,c,b,a\n"
            "a += b\n"
            "c -= d\n"
            "e, f = f + 2, e - 2\n"
            "g *= -3\n"
            "h += i - j\n"
            "a, g = g, a\n"
            "b -= a\n"
            "d = c + f\n"
            "i, j = j, i\n"
            "e += i\n"
            "j = a + b + c + d + e + f + g + h + i + j",
            ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j"),
            (
                (0, 0, 0, -3, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 3, 0, 0, 0, 0, 1, 0, 0),
                (0, 0, 0, 0, 0, 0, -1, 1, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, -1, 1, 0, 0, -2),
                (1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 2),
                (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, -2),
                (0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0),
                (-1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
                (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (1, 2, 1, 0, 1, 2, -2, 2, 2, 1, -2),
            ),
        ),
    )
