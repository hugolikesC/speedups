"""Check the reader against numerical updates on independent input vectors."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def numeric(actions, inputs):
    """Hand calculations for the fixed instruction cards below."""
    s, b, c, f = inputs
    for action in actions:
        if action == 0:
            s, b = b, s
        elif action == 1:
            c += s - b - b
        elif action == 2:
            f += 3 * (c + s)
        elif action == 3:
            b *= -6
        elif action == 4:
            s = f - b + 1
        elif action == 5:
            s, c, f = c + 3, -2 * (s + b), s
        elif action == 6:
            f = -7
        elif action == 7:
            b = 0
        elif action == 8:
            c = 3 * f - 3 * b - 12 * s
        elif action == 9:
            s += 2 * b - 2 * f
    return s, b, c, f


def verify(source, names, want):
    assert source.isascii() and len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    got = parse(source, names)
    assert type(got) is tuple and len(got) == len(names)
    for row in got:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert got == want, (source, names, got, want)
    return got


def check_blocks():
    names = ("stock", "Bin2", "cart_on", "fee")
    cards = (
        "stock,Bin2=Bin2,stock",
        "cart_on += stock-2*Bin2",
        "fee-=(cart_on+stock)*(2-5)",
        "Bin2 *= (1 - 3) * (2 + 1)",
        "stock = fee - (Bin2 - 4) - 3",
        "cart_on, fee, stock = (stock+Bin2)*-2, stock, cart_on - -3",
        "fee = -7",
        "Bin2=(fee+stock)*(5-5)+(Bin2-Bin2)",
        "cart_on = (2+1)*(fee - (Bin2+4*stock))",
        "stock -= -2*(Bin2-fee)",
    )
    # Only the reader consumes the text. The oracle follows the card
    # numbers and derives the affine map from zero and the unit vectors.
    units = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
    for actions in product(range(len(cards)), repeat=3):
        text = "\n".join(cards[i] for i in actions)
        offsets = numeric(actions, (0, 0, 0, 0))
        outputs = tuple(numeric(actions, u) for u in units)
        expected = tuple(
            tuple(vector[i] - offset for vector in outputs) + (offset,)
            for i, offset in enumerate(offsets)
        )
        rows = verify(text, names, expected)
        sample = (-17, 25, 3, -7)
        actual = tuple(
            row[-1] + sum(a * b for a, b in zip(row, sample)) for row in rows
        )
        assert actual == numeric(actions, sample)


def check_limits():
    pair = ("x", "y")
    verify("x += 2\ny += x", pair, ((1, 0, 2), (1, 1, 2)))
    verify("x, y = x+2, y+x", pair, ((1, 0, 2), (1, 1, 0)))
    verify("x = ((-4)*(-2+1))*(y-3)\ny = x * -2", pair,
           ((0, 4, -12), (0, -8, 24)))
    # Four million-sized factors exceed the width of a complete
    # two-field row before cancellation restores the promised bounds.
    verify(
        "v = (1000000*1000000*1000000*1000000)*v"
        " - v*1000000*1000000*1000000*1000000 - 1000000*v - 1000000",
        ("v",),
        ((-1000000, -1000000),),
    )
    verify(
        "q, p, spare = 1000000*p-1000000*q+1000000, q-1000000, (spare-spare)-1000000\n"
        "p += 1000000\nspare += p",
        ("spare", "p", "q"),
        ((0, 0, 1, -1000000), (0, 0, 1, 0), (0, 1000000, -1000000, 1000000)),
    )
    verify("v = -1000000\nv *= (3-3)\nv -= 1000000", ("v",), ((0, -1000000),))
    verify("x = ((((((((((((y))))))))))))", pair, ((0, 1, 0), (0, 1, 0)))
    letters = tuple("abcdefghij")
    for width in range(1, 11):
        identity = tuple(
            tuple(int(i == j) for j in range(width)) + (0,) for i in range(width)
        )
        verify("a=a", letters[:width], identity)
        if width == 10:
            verify("a,b,c,d,e,f,g,h,i,j = b,c,d,e,f,g,h,i,j,a",
                   letters, identity[1:] + identity[:1])
            first = (1000000, -1000000) * 5 + (-1000000,)
            verify("a=1000000*(a-b+c-d+e-f+g-h+i-j)-1000000",
                   letters, (first,) + identity[1:])
    verify("x = 2 * y\ny *= 7-3\nx -= x+y", pair, ((0, -4, 0), (0, 4, 0)))
    verify("x *= -2\ny = 3-x\nx += y*2", pair, ((2, 0, 6), (2, 0, 3)))
    # After three pairs the original coordinates are negated, after six
    # the twelve successive assignments restore both original values.
    verify("\n".join(("x += y", "y -= x") * 6), pair, ((1, 0, 0), (0, 1, 0)))


if __name__ == "__main__":
    check_blocks()
    check_limits()
