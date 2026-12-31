"""Complete and partial resets of affine counter blocks."""


def _constants(*values):
    zeros = (0,) * len(values)
    return tuple(zeros + (value,) for value in values)


def cases():
    return (
        (
            "emptydrawers",
            "outbox, inbox = -0, 0",
            ("inbox", "outbox"),
            _constants(0, 0),
        ),
        (
            "closingrates",
            "units, due, cases = -7, 35, 4\n"
            "cases, units, due = units + due, due - cases, 2 * cases - units",
            ("cases", "units", "due"),
            _constants(28, 31, 15),
        ),
        (
            "sharedtotal",
            "aisle, shelf, cart = aisle+shelf+cart+9, aisle+shelf+cart+4, aisle+shelf+cart-2\n"
            "aisle, shelf, cart = aisle-shelf, shelf-cart, cart-aisle",
            ("aisle", "shelf", "cart"),
            _constants(5, 6, -11),
        ),
        (
            "reopen",
            "day, batch = day - shift, day + batch\n"
            "credit += 3 * batch - day\n"
            "shift -= credit\n"
            "credit *= (8 - 2 * 4)\n"
            "batch -= batch\n"
            "day = day - day + 1000000\n"
            "shift *= 0\n"
            "credit += day - 1\n"
            "day *= -1\n"
            "batch, shift = credit - 999997, day + 999996",
            ("day", "batch", "credit", "shift"),
            _constants(-1000000, 2, 999999, -4),
        ),
        (
            "differencegrid",
            "p0 += p9 - p4\n"
            "p1 = p0 + 2\n"
            "p2 = p1 - 5\n"
            "p3 = p2 + 7\n"
            "p4 = p3 - 11\n"
            "p5 = p4 + 13\n"
            "p6 = p5 - 17\n"
            "p7 = p6 + 19\n"
            "p8 = p7 - 23\n"
            "p9 = p8 + 29\n"
            "p0,p1,p2,p3,p4,p5,p6,p7,p8,p9 = p1-p0,p2-p1,p3-p2,p4-p3,p5-p4,"
            "p6-p5,p7-p6,p8-p7,p9-p8,p0-p9\n"
            "p0, p9 = p9 + 1, p0 - 1",
            ("p0", "p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8", "p9"),
            _constants(-13, -5, 7, -11, 13, -17, 19, -23, 29, 1),
        ),
        (
            "savedcopy",
            "spare, red, blue = red, 11, -5\n"
            "green = red + blue\n"
            "red *= 0\n"
            "blue = 0\n"
            "green, spare = spare - green, green",
            ("red", "green", "blue", "spare"),
            ((0, 0, 0, 0, 0),
             (1, 0, 0, 0, -6),
             (0, 0, 0, 0, 0),
             (0, 0, 0, 0, 6)),
        ),
        (
            "projection",
            "p, q = (p+q)*-3 + 7, 3*(q+p) - 4\n"
            "r -= p\n"
            "p += q\n"
            "q = p - q + r\n"
            "r = r - q",
            ("p", "q", "r"),
            ((0, 0, 0, 3), (0, 0, 1, 0), (3, 3, 0, -7)),
        ),
        (
            "lateoffset",
            "binA, binB, binC, binD = binD, binC, binB, binA\n"
            "binC = 1000000*1000000*(binA-binB) + binC - 999999*1000000*(binA-binB)\n"
            "binA, binB = binA-binB, binC\n"
            "binC -= 1000000 * binA\n"
            "binD, reserve = (reserve-binD)*-2, binD+binC--3",
            ("binA", "binB", "binC", "binD", "reserve"),
            ((0, 0, -1, 1, 0, 0),
             (0, 1, -1000000, 1000000, 0, 0),
             (0, 1, 0, 0, 0, 0),
             (2, 0, 0, 0, -2, 0),
             (1, 1, 0, 0, 0, 3)),
        ),
    )
