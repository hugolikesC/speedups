"""Use hand-written arithmetic on basis vectors to verify the reader."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


LINES = (
    "X2, y_1 = y_1, X2",
    "X2 += 2*y_1-3",
    "y_1-=X2--2*z",
    "z *= (3-5)",
    "X2 = (z - y_1)*-3+X2",
    "y_1 = -7",
    "X2, y_1, z = z - 2, X2 + y_1, X2-y_1",
    "z = 5*z - (z * (6-1) - y_1)",
    "X2 = (2 * 3 - 2) * (y_1 - z * 2) + (-5)",
    "z,X2=X2-z,z+1",
)


def numeric(line, point):
    # Independent simplified formulas. No input text is executed.
    x, y, z = point
    if line == 0:
        return y, x, z
    if line == 1:
        return x + 2*y - 3, y, z
    if line == 2:
        return x, y - x - 2*z, z
    if line == 3:
        return x, y, -2*z
    if line == 4:
        return x + 3*y - 3*z, y, z
    if line == 5:
        return x, -7, z
    if line == 6:
        return z - 2, x + y, x - y
    if line == 7:
        return x, y, y
    if line == 8:
        return 4*y - 8*z - 5, y, z
    assert line == 9
    return z + 1, y, x - z


def check(source, names, expected):
    assert len(source) <= 1024 and 1 <= len(source.splitlines()) <= 12
    got = parse(source, names)
    assert type(got) is tuple and len(got) == len(names)
    for row in got:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert got == expected, (source, names, got, expected)


def combinations():
    names = ("X2", "y_1", "z")
    basis = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    for a, b, c in product(range(len(LINES)), repeat=3):
        points = basis
        for line in (a, b, c):
            points = tuple(numeric(line, point) for point in points)
        # Read the three coefficient columns from unit responses, with
        # the value at the origin removed. Rotate the name order too.
        order = ((0, 1, 2), (1, 2, 0), (2, 0, 1))[(a + b + c) % 3]
        rows = tuple(
            tuple(points[j+1][i] - points[0][i] for j in order) + (points[0][i],)
            for i in order
        )
        sample = "\n".join((LINES[a], LINES[b], LINES[c]))
        check(sample, tuple(names[i] for i in order), rows)


def boundaries():
    check("x += 2\ny += x", ("x", "y"), ((1, 0, 2), (1, 1, 2)))
    check("x,y = x+2,y+x", ("x", "y"), ((1, 0, 2), (1, 1, 0)))
    check("x=0\nx*=5-2\nx+=2\nx-=x", ("x",), ((0, 0),))
    check("x *= (4 - 7) * (-2 + 5)\nx-= -13", ("x",), ((-9, 13),))
    check("x=1000000*x-1000000*y+1000000", ("x", "y"),
          ((1000000, -1000000, 1000000), (0, 1, 0)))
    check("x,y=-1000000*x+1000000*y-1000000,1000000*x-1000000*y+1000000",
          ("x", "y"), ((-1000000, 1000000, -1000000), (1000000, -1000000, 1000000)))

    # The first difference temporarily encodes to zero. Four million-sized
    # factors then force intermediates wider than the complete output row.
    check("x=(x-65536*65536)+65536*65536", ("x",), ((1, 0),))
    check("x=x*1000000*1000000*1000000*1000000-(1000000*1000000)*(1000000*1000000)*x-1000000",
          ("x",), ((0, -1000000),))
    check("a = -1*a-b-c-d-e-f-g-h-i-j-1", tuple("abcdefghij"),
          ((-1,) * 11,) + tuple(tuple(int(i == j) for j in range(11)) for i in range(1, 10)))
    check("a,b,c,d,e,f,g,h,i,j=b,c,d,e,f,g,h,i,j,a", tuple("abcdefghij"),
          tuple(tuple(int(j == (i+1) % 10) for j in range(11)) for i in range(10)))
    check("x += 1\nx += 2\nx += 3\nx += 4\nx += 5\nx += 6\n"
          "x += 7\nx += 8\nx += 9\nx += 10\nx += 11\nx += 12",
          ("x",), ((1, 78),))
    check("account_02 = 2 + (3 * (9 - (1 - (2 - 3))))", ("account_02",), ((0, 23),))


if __name__ == "__main__":
    combinations()
    boundaries()
    print("Verified 1000 ordered three-line cases and 12 boundary blocks")
