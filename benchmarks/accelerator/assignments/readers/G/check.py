"""Numerical witnesses for a text-only affine reader."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def examples(a, b, c):
    # Each literal fragment has a hand-written numeric result. Nothing in
    # the text is used by the oracle to determine the numeric operations.
    return (
        ("x,y=y,x", (b, a, c)),
        ("x,y,z = z,x,y", (c, a, b)),
        ("x,y,z=y+2,x-3,x+y-z", (b+2, a-3, a+b-c)),
        ("x=y\ny=x", (b, b, c)),
        ("x += y\ny -= x", (a+b, -a, c)),
        ("x+=2\ny+=x", (a+2, b+a+2, c)),
        ("y*=-3", (a, -3*b, c)),
        ("x *= (3-7)*(2-1)", (-4*a, b, c)),
        ("z = -2*x + 3*(y-4)+1", (a, b, -2*a+3*b-11)),
        ("x = 10 - (y-z*2)", (10-b+2*c, b, c)),
        ("x=(y+z)*(-2+5)*-1", (-3*(b+c), b, c)),
        ("x=y--2*z", (b+2*c, b, c)),
        ("x=-8\nz=x+2*y", (-8, b, 2*b-8)),
        ("x=x-x+z-z", (0, b, c)),
        ("x, y = 3, x+y\nz+=x-y", (3, a+b, c+3-a-b)),
        ("z-=z\nz+=x+y", (a, b, a+b)),
        ("y=x+z\nx=2*y\nz-=x", (2*(a+c), a+c, -2*a-c)),
        ("x,y,z = 5*-2, -2*3+9, 7-3*2", (-10, 3, 1)),
        ("x=2*(3*(x+4)-2*(y-1))-z", (6*a-4*b-c+28, b, c)),
        ("x-=(3*z-x)*2", (3*a-6*c, b, c)),
        ("x,z = y*0, (x+1)*0+z", (0, b, c)),
        ("x=x-y-z-4-5", (a-b-c-9, b, c)),
        ("x+=x\ny=y\nx*=(1+2)*(1+1)", (12*a, b, c)),
        ("x=(5-(x+y))*(2+-1)\nz=(z+x)*3-2*2", (5-a-b, b, 3*(c-a-b)+11)),
    )


def checked(source, names):
    matrix = parse(source, names)
    assert type(matrix) is tuple and len(matrix) == len(names)
    for row in matrix:
        assert type(row) is tuple and len(row) == len(names)+1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    return matrix


def compositions():
    # Zero and the three basis vectors determine every affine coefficient.
    points = ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (17, -6, 9))
    outcomes = {}
    for point in points:
        for first, middle in examples(*point):
            for second, end in examples(*middle):
                outcomes.setdefault((first, second), []).append(end)
    assert len(outcomes) == 576
    for blocks, expected in outcomes.items():
        # Pair the fragments as input data only.
        source = "\n".join(blocks)
        matrix = checked(source, ("x", "y", "z"))
        for point, want in zip(points, expected):
            vector = point + (1,)
            actual = tuple(sum(k*v for k, v in zip(row, vector)) for row in matrix)
            assert actual == want, (blocks, point, actual, want)
    return len(outcomes)


def boundaries():
    pair = ("x", "y")
    assert checked("x += 2\ny += x", pair) == ((1, 0, 2), (1, 1, 2))
    assert checked("x,y=x+2,y+x", pair) == ((1, 0, 2), (1, 1, 0))
    assert checked("x, y = y, x\nx *= -1", ("y", "x")) == ((0, 1, 0), (-1, 0, 0))
    assert checked("x *= 8-8\ny = x*7+2", pair) == ((0, 0, 0), (0, 0, 2))
    assert checked("x = x-x\ny = (9-9)*x", pair) == ((0, 0, 0), (0, 0, 0))
    # A variable is syntactically nonconstant even after a zero assignment.
    for unsupported in ("x=0\ny*=x", "x = (y-y)*x", "x*=y-y"):
        try:
            parse(unsupported, pair)
        except ValueError:
            continue
        raise AssertionError("a variable product was mistaken for scaling")
    assert checked("x=-1000000\ny=1000000*x0", ("x", "x0", "y")) == (
        (0, 0, 0, -1000000), (0, 1, 0, 0), (0, 1000000, 0, 0))
    many = ("x+=1\nx+=2\nx+=3\nx+=4\nx+=5\nx+=6\n"
            "x+=7\nx+=8\nx+=9\nx+=10\nx+=11\nx+=12")
    assert checked(many, ("x",)) == ((1, 78),)
    wide = ("x=1000000*1000000*1000000*1000000*(x+1)"
            "-(x+1)*1000000*1000000*1000000*1000000+x-2")
    assert checked(wide, ("x",)) == ((1, -2),)
    deep = "x=x*2*3*4*5*6*7*8*9*10*11*12*13*14*15*0"
    assert checked(deep, ("x",)) == ((0, 0),)
    names = ("w", "H", "xy_", "a1", "b2", "c3", "d4", "e5", "f6", "g7")
    for width in range(1, 11):
        identity = tuple(tuple(int(i == j) for j in range(width)) for i in range(width))
        result = checked("w = (w) + 3", names[:width])
        assert result == tuple(row + (3 if i == 0 else 0,) for i, row in enumerate(identity))
    reverse = "w,H,xy_,a1,b2,c3,d4,e5,f6,g7=g7,f6,e5,d4,c3,b2,a1,xy_,H,w"
    assert checked(reverse, names) == tuple(row + (0,) for row in reversed(identity))


if __name__ == "__main__":
    count = compositions()
    boundaries()
    print(f"OK, {count} block pairs, five inputs per pair and boundary cases")
