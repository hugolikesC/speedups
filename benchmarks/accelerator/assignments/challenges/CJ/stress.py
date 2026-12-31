"""Eight legal assignment blocks with repeated right-hand terms."""


def cases():
    return (
        (
            "copies",
            "qty = fee + fee",
            ("qty", "fee"),
            ((0, 2, 0), (0, 1, 0)),
        ),
        (
            "siblings",
            "left, right = left - right + 4, left - right + 4\n"
            "left += left",
            ("right", "left"),
            ((-1, 1, 4), (-2, 2, 8)),
        ),
        (
            "rebound",
            "carry = day + week + 7\n"
            "day -= day + week + 7\n"
            "week = day + week + 7",
            ("week", "carry", "day"),
            ((0, 0, 0, 0), (1, 0, 1, 7), (-1, 0, 0, -7)),
        ),
        (
            "nested",
            "total = (base-gap+3)*(4-7) - -2*(base-gap+3) + (base-gap+3) + tax",
            ("base", "gap", "tax", "total"),
            (
                (1, 0, 0, 0, 0),
                (0, 1, 0, 0, 0),
                (0, 0, 1, 0, 0),
                (0, 0, 1, 0, 0),
            ),
        ),
        (
            "boundary",
            "charge = 500000*(lot-lot2+1) + (lot-lot2+1)*500000\n"
            "lot2, lot = charge - charge, lot2 + lot2",
            ("lot2", "lot", "charge"),
            (
                (0, 0, 0, 0),
                (2, 0, 0, 0),
                (-1000000, 1000000, 0, 1000000),
            ),
        ),
        (
            "split",
            "net, reserve = gross + delta - 6, gross + delta - 6\n"
            "net *= (2 - 5)\n"
            "reserve *= 0\n"
            "reserve += 10\n"
            "audit, gross = net + reserve, net + reserve\n"
            "audit -= gross + net",
            ("gross", "reserve", "net", "delta", "audit"),
            (
                (-3, 0, 0, -3, 0, 28),
                (0, 0, 0, 0, 0, 10),
                (-3, 0, 0, -3, 0, 18),
                (0, 0, 0, 1, 0, 0),
                (3, 0, 0, 3, 0, -18),
            ),
        ),
        (
            "cascade",
            "a, b = a+b+1, a+b+1\n"
            "c += a+b+1\n"
            "b -= c\n"
            "d += a+b+1\n"
            "a += d\n"
            "e += a+b+1\n"
            "b -= e\n"
            "f += a+b+1\n"
            "a -= f\n"
            "c, d = a+b+1, a+b+1\n"
            "e -= c\n"
            "d += f",
            ("a", "b", "c", "d", "e", "f"),
            (
                (1, 1, -1, 1, 1, -1, 1),
                (-1, -1, 1, -1, -1, 0, -2),
                (0, 0, 0, 0, 0, -1, 0),
                (0, 0, 0, 0, -1, 0, 0),
                (0, 0, -2, 1, 1, 1, 0),
                (0, 0, 0, 0, -1, 1, 0),
            ),
        ),
        (
            "wide",
            "p0,p1,p2,p3,p4,p5,p6,p7,p8,p9 = "
            "p0+p1,p0+p1,p2-p3,p2-p3,p4+5,p4+5,6-p6,6-p6,p8+p9,p8+p9\n"
            "p1,p3,p5,p7,p9 = p0+p2,p2+p4,p4+p6,p6+p8,p8+p0\n"
            "p0,p2,p4,p6,p8 = p1-p3,p3-p5,p5-p7,p7-p9,p9-p1",
            ("p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9"),
            (
                (1, 1, 0, 0, -1, 0, 0, 0, 0, 0, -5),
                (1, 1, 1, -1, 0, 0, 0, 0, 0, 0, 0),
                (0, 0, 1, -1, 0, 0, 1, 0, 0, 0, -6),
                (0, 0, 1, -1, 1, 0, 0, 0, 0, 0, 5),
                (0, 0, 0, 0, 1, 0, 0, 0, -1, -1, 5),
                (0, 0, 0, 0, 1, 0, -1, 0, 0, 0, 11),
                (-1, -1, 0, 0, 0, 0, -1, 0, 0, 0, 6),
                (0, 0, 0, 0, 0, 0, -1, 0, 1, 1, 6),
                (0, 0, -1, 1, 0, 0, 0, 0, 1, 1, 0),
                (1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 0),
            ),
        ),
    )
