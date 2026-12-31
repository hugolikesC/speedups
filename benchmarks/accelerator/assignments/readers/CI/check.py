"""Check rows on affine bases and on hand-derived boundary examples."""

from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


NAMES = ("stock_A", "w2", "rate", "spare")
LINES = (
    "stock_A += w2",
    "w2,stock_A = stock_A,w2",
    "rate-=stock_A--7",
    "stock_A *= (4-9)",
    "w2 = (rate + stock_A) * (1 - 3) + w2",
    "stock_A,w2,rate=rate-(w2-stock_A),-3*stock_A,10-w2",
    "rate = 11",
    "stock_A = 1000000 * (stock_A - stock_A) + (w2 - w2) * 3",
    "w2 += -8*-2 - rate",
    "stock_A, rate = 3*(w2-rate)-stock_A, rate + stock_A*2",
)


def outcome(choices, point):
    # These numerical rules are independent of the text and the packing.
    a, b, c, idle = point
    for i in choices:
        if i == 0:
            a = b + a
        elif i == 1:
            a, b = b, a
        elif i == 2:
            c = c - a - 7
        elif i == 3:
            a = -5 * a
        elif i == 4:
            b = b - 2 * c - 2 * a
        elif i == 5:
            a, b, c = c + a - b, -3 * a, 10 - b
        elif i == 6:
            c = 11
        elif i == 7:
            a = 0
        elif i == 8:
            b = b + 16 - c
        else:
            a, c = 3 * b - 3 * c - a, a + a + c
    return a, b, c, idle


def verify(source, names, expected):
    actual = parse(source, names)
    d = len(names)
    assert type(actual) is tuple and len(actual) == d
    for row in actual:
        assert type(row) is tuple and len(row) == d + 1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert actual == expected, (source, names, actual, expected)
    return actual


def triples():
    origin = (0, 0, 0, 0)
    basis = tuple(tuple(int(i == j) for j in range(4)) for i in range(4))
    for choices in product(range(len(LINES)), repeat=3):
        source = "\n".join(LINES[i] for i in choices)
        offset = outcome(choices, origin)
        images = tuple(outcome(choices, point) for point in basis)
        expected = tuple(tuple(image[i] - value for image in images) + (value,)
                         for i, value in enumerate(offset))
        rows = verify(source, NAMES, expected)
        point = (-73, 101, 7, -5)
        actual = tuple(sum(a * b for a, b in zip(row, point + (1,))) for row in rows)
        assert actual == outcome(choices, point)


def boundaries():
    verify("a += 2\nb += a", ("a", "b"), ((1, 0, 2), (1, 1, 2)))
    verify("a,b=a+2,b+a", ("a", "b"), ((1, 0, 2), (1, 1, 0)))
    verify("x = -1000000", ("x",), ((0, -1000000),))
    verify("x*=(-2 * -3 - 5) * (4 - 7)\nx -= -4", ("x",), ((-3, 4),))
    verify("left2=-1000000*left2+1000000*z-1000000\ncarry*=0",
           ("z", "left2", "carry"), ((1, 0, 0, 0), (1000000, -1000000, 0, -1000000),
                                     (0, 0, 0, 0)))
    # A temporary coefficient exceeds the complete two-word output width.
    verify("x=(1000000*1000000*1000000*1000000*1000000+7)*x"
           "-1000000*1000000*1000000*1000000*1000000*x-11", ("x",), ((7, -11),))
    # Two different formal terms collide at the chosen radix before
    # cancellation. No intermediate value may be unpacked or truncated.
    verify("a=(65536*65536*b-a)+a-(65536*65536-1)*b",
           ("a", "b"), ((0, 1, 0), (0, 1, 0)))
    verify("b = (3+(4*2)-1)*(b-2*(a-1))\na+=-2*(b-a)",
           ("a", "b"), ((43, -20, -40), (-20, 10, 20)))
    verify("a = 2\nb*=0\na += b\nc,a=a,c\nb-=3*c\nc=b+2*a\na=b-1\nb+=5\n"
           "c-=c-a\nc*=-2\na+=c\na,b,c=c,b,a",
           ("a", "b", "c"), ((0, 0, 0, 14), (0, 0, 0, -1), (0, 0, 0, 7)))
    names = ("q", "t", "beta2", "H", "g", "a", "c", "J", "y", "u")
    units = tuple(tuple(int(i == j) for j in range(11)) for i in range(10))
    verify("q,t,beta2,H,g,a,c,J,y,u = t,beta2,H,g,a,c,J,y,u,q",
           names, units[1:] + units[:1])
    verify("u -= 21", names, units[:-1] + (units[-1][:-1] + (-21,),))
    # Adjacent signed extremes exercise every word and every row boundary.
    verify("q=q+t+beta2+H+g+a+c+J+y+u\nq*=-1000000\nq-=1000000\n"
           "q,t,beta2,H,g,a,c,J,y,u=q,-1*q,q,-1*q,q,-1*q,q,-1*q,q,-1*q",
           names, ((-1000000,) * 11, (1000000,) * 11) * 5)
    for dimension in range(1, 11):
        identity = tuple(tuple(int(i == j) for j in range(dimension + 1))
                         for i in range(dimension))
        verify("q=q+-0", names[:dimension], identity)


if __name__ == "__main__":
    triples()
    boundaries()
