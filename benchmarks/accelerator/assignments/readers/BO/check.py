"""Check row encodings against independent numeric probes built with each case."""

import ast
from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


FIELDS = ("r", "R", "r1", "r_1", "rate", "base_2", "Z0", "zone", "rowA", "Q__")


def verify(source, names, expected):
    assert source.isascii() and len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    assert sum(1 for _ in ast.walk(ast.parse(source))) <= 200
    assert all(abs(n) <= 1000000 for row in expected for n in row)
    result = parse(source, names)
    assert type(result) is tuple and len(result) == len(names)
    assert all(type(row) is tuple and len(row) == len(names) + 1 and
               all(type(x) is int for x in row) for row in result)
    assert result == expected, (source, names, result, expected)


def fixed():
    xy = ("x", "y")
    verify("x += 2\ny += x", xy, ((1, 0, 2), (1, 1, 2)))
    verify("x,y=x+2,y+x", xy, ((1, 0, 2), (1, 1, 0)))
    verify("y, x = x, y", xy, ((0, 1, 0), (1, 0, 0)))
    verify("x,y,z = y,z,x\nx+=y\nz=x\nx-=z\ny*=-2\nz-=y*-3", ("x", "y", "z"),
           ((0, 0, 0, 0), (0, 0, -2, 0), (0, 1, -5, 0)))
    verify("x=-2*3+x*4-5*y*-2+(-3)*(-4)-1\ny-=x--2", xy,
           ((4, 10, 5), (-4, -9, -7)))
    verify("x=0\ny=x+y*(5-2*3)\nx-=y", xy, ((0, 1, 0), (0, -1, 0)))
    verify("x-=x-(-3+9)+1-(2*3)", ("x",), ((0, 11),))
    verify("x=(((x)))\nx*=(2-(3+-1))\nx-=-2", ("x",), ((0, 2),))
    verify("x, y = -1000000*x+1000000*y-1000000,1000000*x-1000000*y+1000000",
           xy, ((-1000000, 1000000, -1000000), (1000000, -1000000, 1000000)))
    # Both products exceed a 32-bit cell before cancellation.
    verify("x=(1000000*1000000)*x-1000000*x*1000000-1000000*y-1000000",
           xy, ((0, -1000000, -1000000), (0, 1, 0)))
    verify("\n".join(["r1 -= -2"] * 12), ("r1",), ((1, 24),))
    full = "A" + "_" * 510
    verify(full + "= " + full, (full,), ((1, 0),))
    rotate = ",".join(FIELDS) + "=" + ",".join(FIELDS[1:] + FIELDS[:1])
    verify(rotate, FIELDS, tuple(tuple(int((i + 1) % 10 == j) for j in range(10))
                                 + (0,) for i in range(10)))
    # Place alternating signed limits in every coefficient of one row.
    lines = ["Q__*=-1000000"]
    for i, key in enumerate(FIELDS[:-1]):
        op = "+=" if i % 2 == 0 else "-="
        lines.append(f"Q__{op}1000000*{key}")
    lines.append("Q__-=1000000")
    lines.append(",".join(FIELDS) + "=" + ",".join(FIELDS[-1:] + FIELDS[:-1]))
    first = (1000000, -1000000) * 5 + (-1000000,)
    rest = tuple(tuple(int(i == j) for j in range(10)) + (0,) for i in range(9))
    verify("\n".join(lines), FIELDS, (first,) + rest)


def precedence():
    # No grouping parentheses. Substitute the first row into the second.
    for a, b, c in product((-4, -1, 0, 3), repeat=3):
        block = (f"r={a}*R-r*{b}+{c}*r1*-2--3\n"
                 f"R-=r*2-r1*-3+5\n"
                 f"r1*=2+{a}*{b}-{c}")
        verify(block, FIELDS[:3], ((-b, a, -2*c, 3),
                                   (2*b, 1-2*a, 4*c-3, -11),
                                   (0, 0, 2+a*b-c, 0)))


def combine(op, left, right):
    if op == "+":
        return tuple(x + y for x, y in zip(left, right))
    if op == "-":
        return tuple(x - y for x, y in zip(left, right))
    assert op == "*"
    return tuple(x * y for x, y in zip(left, right))


def term(rng, names, probes, constant, depth=2):
    """Construct text and scalar outcomes together, without reading the text."""
    if not depth or rng.randrange(4) == 0:
        if not constant and rng.randrange(3):
            key = rng.choice(names)
            return key, probes[key]
        n = rng.randint(-2, 2)
        return str(n), (n,) * (len(names) + 1)
    op = rng.choice("+-*")
    left_fixed = constant or (op == "*" and rng.randrange(2) == 0)
    right_fixed = constant or (op == "*" and not left_fixed)
    left, a = term(rng, names, probes, left_fixed, depth - 1)
    right, b = term(rng, names, probes, right_fixed, depth - 1)
    gap = rng.choice(("", " ", "  "))
    return f"({left}{gap}{op}{gap}{right})", combine(op, a, b)


def generated(rng, case):
    d = case % 10 + 1
    names = tuple(rng.sample(FIELDS, d))
    # Position zero is the origin. Positions 1 through d are unit inputs.
    probes = {key: tuple(int(j == i + 1) for j in range(d + 1))
              for i, key in enumerate(names)}
    lines = []
    for line in range(4):
        if d > 1 and line == case % 4:
            targets = rng.sample(names, rng.randint(2, min(d, 3)))
            op = "="
        else:
            targets = [rng.choice(names)]
            op = rng.choice(("=", "+=", "-=", "*="))
        pieces = [term(rng, names, probes, op == "*=") for _ in targets]
        gap = rng.choice(("", " ", "  "))
        sep = "," + gap
        lines.append(sep.join(targets) + gap + op + gap +
                     sep.join(text for text, _ in pieces))
        # All scalar outcomes were calculated before any column changes.
        for key, (_, values) in zip(targets, pieces):
            probes[key] = values if op == "=" else combine(op[0], probes[key], values)
            assert abs(probes[key][0]) <= 1000000
            assert all(abs(v - probes[key][0]) <= 1000000 for v in probes[key][1:])
    expected = tuple(tuple(v - p[0] for v in p[1:]) + (p[0],)
                     for p in probes.values())
    verify("\n".join(lines), names, expected)


if __name__ == "__main__":
    fixed()
    precedence()
    generator = Random(907)
    for index in range(400):
        generated(generator, index)
    print("400 numeric probe blocks, 64 precedence cases and 14 fixed cases passed")
