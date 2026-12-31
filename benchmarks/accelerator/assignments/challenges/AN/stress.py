"""Hand-derived affine rows for simultaneous and overlapping rotations."""


def cases():
    return (
        (
            "swap",
            "left, right = right, left",
            ("left", "right"),
            ((0, 1, 0), (1, 0, 0)),
        ),
        (
            "handover",
            "a, b, c = b, c, a\n"
            "b += a - c",
            ("a", "b", "c"),
            ((0, 1, 0, 0), (-1, 1, 1, 0), (1, 0, 0, 0)),
        ),
        (
            "compass",
            "west,north,east,south=north+3,east-2,-2*south,west--5",
            ("north", "east", "south", "west"),
            (
                (0, 1, 0, 0, -2),
                (0, 0, -2, 0, 0),
                (0, 0, 0, 1, 5),
                (1, 0, 0, 0, 3),
            ),
        ),
        (
            "overlap",
            "p0, p1, p2 = p1, p2, p0\n"
            "p2, p3, p4 = p4, p2, p3\n"
            "p0 += 2 * p2 - p4\n"
            "p1, p3 = p3 - p1, p1 + p3",
            ("p0", "p1", "p2", "p3", "p4"),
            (
                (0, 1, 0, -1, 2, 0),
                (1, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 1, 0),
                (1, 0, 1, 0, 0, 0),
                (0, 0, 0, 1, 0, 0),
            ),
        ),
        (
            "recount",
            "tally += w - 2 * w1\n"
            "w,w1,w10,w_1,W = W,w,w1,w10,w_1\n"
            "tally -= w1 - 2 * w10\n"
            "W *= 3 - 2 * 2",
            ("w", "w1", "w10", "w_1", "W", "tally"),
            (
                (0, 0, 0, 0, 1, 0, 0),
                (1, 0, 0, 0, 0, 0, 0),
                (0, 1, 0, 0, 0, 0, 0),
                (0, 0, 1, 0, 0, 0, 0),
                (0, 0, 0, -1, 0, 0, 0),
                (0, 0, 0, 0, 0, 1, 0),
            ),
        ),
        (
            "cancellation",
            "gate, tray, stack = tray * 1000000 - 1000000, -1000000 * stack + 1000000, gate\n"
            "stack += (gate + tray) * (1000000 * 1000000 * 1000000)"
            " - (tray + gate) * 1000000 * (1000000 * 1000000) + gate + tray + 17",
            ("gate", "tray", "stack"),
            (
                (0, 1000000, 0, -1000000),
                (0, 0, -1000000, 1000000),
                (1, 1000000, -1000000, 17),
            ),
        ),
        (
            "restart",
            "stock = stock + buffer\n"
            "stock, buffer, spent = buffer, spent, stock\n"
            "spent *= 4 - (3 - 1) * 2\n"
            "buffer -= (stock - 2) * (-3 + 2)\n"
            "stock, spent = spent - 4, stock + spent\n"
            "buffer += stock",
            ("stock", "buffer", "spent", "reserve"),
            (
                (0, 0, 0, 0, -4),
                (0, 1, 1, 0, -6),
                (0, 1, 0, 0, 0),
                (0, 0, 0, 1, 0),
            ),
        ),
        (
            "carousel",
            "a,b,c,d,e,f,g,h,i,j = b,c,d,e,f,g,h,i,j,a\n"
            "a += j\n"
            "c -= b\n"
            "e *= -2\n"
            "g += 11\n"
            "i -= h * 3\n"
            "b,d,f,h,j = j,b,d,f,h\n"
            "a,c,e,g,i = c,e,g,i,a\n"
            "b += i\n"
            "d -= a\n"
            "j,a,f = a + f, j - 1, f - a\n"
            "h *= 1 - (2 + 3)",
            ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j"),
            (
                (0, 0, 0, 0, 0, 0, 0, 0, 1, 0, -1),
                (2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, -2, 0, 0, 0, 0, 0),
                (0, 0, 2, -1, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 11),
                (0, 0, 1, -1, 1, 0, 0, 0, 0, 0, 0),
                (0, 0, 0, 0, 0, 0, 0, 0, -3, 1, 0),
                (0, 0, 0, 0, 0, 0, -4, 0, 0, 0, 0),
                (1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, -1, 1, 1, 0, 0, 0, 0, 0, 0),
            ),
        ),
    )
