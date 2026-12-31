"""Affine blocks that restore the starting coordinates or narrowly miss them."""


def _identity(d):
    return tuple(tuple(int(i == j) for j in range(d)) + (0,) for i in range(d))


def cases():
    return (
        (
            "offsetrotation",
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5",
            ("row", "col"),
            _identity(2),
        ),
        (
            "fullshear",
            "width += 1000 * (inset - 1)\n"
            "height += 999 * width\n"
            "height += 1000 * (inset - 1)\n"
            "width -= 1000 * (inset - 1)\n"
            "height -= 999 * width\n"
            "height -= 1000000 * (inset - 1)",
            ("height", "inset", "width"),
            _identity(3),
        ),
        (
            "reversedbalances",
            "balance += credit - debit\n"
            "balance *= -1\n"
            "credit, debit = debit, credit\n"
            "balance -= credit - debit\n"
            "balance *= 2 - 3\n"
            "credit, debit = debit, credit",
            ("credit", "debit", "balance", "carry"),
            _identity(4),
        ),
        (
            "interleavedcycles",
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i\n"
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i\n"
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i\n"
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i\n"
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i\n"
            "a,b,c,d,e,f,g,h,i,j = b+5,c-5,a,f,d,e,h-9,g+9,j,i",
            ("j", "e", "b", "d", "i", "h", "a", "c", "g", "f"),
            _identity(10),
        ),
        (
            "shortshear",
            "width += 1000 * (inset - 1)\n"
            "height += 999 * width\n"
            "height += 1000 * (inset - 1)\n"
            "width -= 1000 * (inset - 1)\n"
            "height -= 999 * width\n"
            "height -= 999999 * (inset - 1)",
            ("inset", "width", "height"),
            ((1, 0, 0, 0), (0, 1, 0, 0), (1, 0, 1, -1)),
        ),
        (
            "wideexchange",
            "left, right = 1000000*1000000*1000000*(1000000*left) - "
            "1000000*(1000000*(1000000*(left*1000000))) + right + 1000000, left - -4",
            ("right", "left"),
            ((0, 1, 4), (1, 0, 1000000)),
        ),
        (
            "erasedquantity",
            "rate, units = units - rate, rate\n"
            "units *= (3 - 3)\n"
            "rate += -2 * (units - 5)\n"
            "units, total = total - rate, units + rate",
            ("units", "total", "rate"),
            ((-1, 1, 1, -10), (1, 0, -1, 10), (1, 0, -1, 10)),
        ),
        (
            "nestedreturn",
            "col, row = row, col\n"
            "col += 2 * margin\n"
            "margin -= 3\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = 17 - row, col + row - 5\n"
            "col, row = row + margin, col - margin\n"
            "margin *= -1\n"
            "row += 2 * margin",
            ("margin", "row", "col"),
            ((-1, 0, 0, 3), (-1, 1, 0, 9), (1, 0, 1, -3)),
        ),
    )
