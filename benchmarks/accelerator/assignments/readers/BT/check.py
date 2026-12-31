"""Recover coefficients independently from numeric samples of synthetic steps."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def depth(node):
    return 1 + max((depth(child) for child in ast.iter_child_nodes(node)
                    if isinstance(child, ast.expr)), default=0)


def check_limits(source, names):
    assert len(set(names)) == len(names) and 1 <= len(names) <= 10
    assert all(ch.isalnum() or ch in "_ (),+-*=\n" for ch in source)
    tree = ast.parse(source)
    assert sum(1 for _ in ast.walk(tree)) <= 200
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            assert node.id in names
        elif isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1000000
    for line in tree.body:
        value = line.value
        for item in value.elts if isinstance(value, ast.Tuple) else [value]:
            assert depth(item) <= 16 and sum(1 for _ in ast.walk(item)) <= 48


def verify(source, names, expected):
    assert source.isascii() and len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    check_limits(source, names)
    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == len(names)
    for row in actual:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(c) is int and abs(c) <= 1000000 for c in row)
    assert actual == expected, (source, names, expected, actual)


def fixed_examples():
    verify("x += 2\ny += x", ("x", "y"), ((1, 0, 2), (1, 1, 2)))
    verify("x, y = x+2, y+x", ("x", "y"), ((1, 0, 2), (1, 1, 0)))
    verify("x, y = y, x\nz -= x - y\nx *= 2 - 5", ("x", "y", "z"),
           ((0, -3, 0, 0), (1, 0, 0, 0), (1, -1, 1, 0)))
    verify("x, y, z = 0, -4, y\nx = z * (1 - 7)\ny -= -21", ("z", "x", "y"),
           ((0, 0, 1, 0), (0, 0, -6, 0), (0, 0, 0, 17)))
    # Individual products exceed a packed word before subtraction.
    verify("x = 1000000*1000000*1000000*x - (1000000*1000000-1)*1000000*x - 1000000\n"
           "y = -1000000*y + 1000000", ("x", "y"),
           ((1000000, 0, -1000000), (0, -1000000, 1000000)))
    # An intermediate multiple of 2**32 occupies its neighbour's word.
    # The simultaneous results simplify to -x, z-y and -z.
    verify("x, y, z = 65536*65536*y - x - 65536*65536*y, "
           "65536*65536*z - y - (65536*65536-1)*z, 65536*65536-z-65536*65536\n"
           "z += x - y", ("x", "y", "z"),
           ((-1, 0, 0, 0), (0, -1, 1, 0), (-1, 1, -2, 0)))
    verify("amount = " + "1+(" * 14 + "amount+1" + ")" * 14, ("amount",), ((1, 15),))
    verify("\n".join(["x,y = y,x"] * 12), ("x", "y"), ((1, 0, 0), (0, 1, 0)))
    letters = tuple("abcdefghij")
    rotation = ",".join(letters) + " = " + ",".join(letters[1:] + letters[:1])
    expected = tuple(tuple(int(j == (i + 1) % 10) for j in range(10)) + (0,)
                     for i in range(10))
    verify(rotation, letters, expected)


def sample(rng, names):
    # Construct assignment text and separately update ordinary integer
    # states. No part of the text is invoked to obtain the numeric answers.
    d = len(names)
    states = [[0] * d]
    for i in range(d):
        basis = [0] * d
        basis[i] = 1
        states.append(basis)
    probe = [rng.randrange(-50, 51) for _ in names]
    states.append(probe.copy())
    lines = []
    for _ in range(rng.randint(1, 6)):
        i = rng.randrange(d)
        j = (i + rng.randrange(1, d)) % d if d > 1 else i
        k = rng.randrange(d)
        x, y, z = names[i], names[j], names[k]
        c = rng.randint(-9, 9)
        f = rng.randint(-3, 3)
        op = rng.randrange(10 if d > 1 else 7)
        if op == 0:
            lines.append(f"{x} = {c}")
            for row in states:
                row[i] = c
        elif op == 1:
            lines.append(f"{x} += 2 * {y} - {z}")
            for row in states:
                row[i] += 2 * row[j] - row[k]
        elif op == 2:
            lines.append(f"{x} -= ({y} + {c})")
            for row in states:
                row[i] -= row[j] + c
        elif op == 3:
            lines.append(f"{x} *= (5 + {f}) - 5")
            for row in states:
                row[i] *= f
        elif op == 4:
            lines.append(f"{x}=({y}+{c})*{f}-{z}")
            for row in states:
                row[i] = (row[j] + c) * f - row[k]
        elif op == 5:
            lines.append(f"{x} = ({z} - {y}) * 19 + 19 * ({y} - {z}) + {c}")
            for row in states:
                row[i] = c
        elif op == 6:
            lines.append(f"{x} = {f} * ({y} - {c}) + {z}")
            for row in states:
                row[i] = f * (row[j] - c) + row[k]
        elif op == 7:
            lines.append(f"{x}, {y} = {y}, {x}")
            for row in states:
                row[i], row[j] = row[j], row[i]
        elif op == 8:
            lines.append(f"{x}, {y} = {x} + {c}, {y} - {x}")
            for row in states:
                row[i], row[j] = row[i] + c, row[j] - row[i]
        else:
            lines.append(f"{x},{y} = {z} * {f}, {x} + {y} - {z}")
            for row in states:
                row[i], row[j] = row[k] * f, row[i] + row[j] - row[k]

    offsets = states[0]
    expected = tuple(tuple(point[i] - offsets[i] for point in states[1:-1]) + (offsets[i],)
                     for i in range(d))
    source = "\n".join(lines)
    verify(source, names, expected)
    assert [sum(a*b for a, b in zip(row, probe + [1])) for row in expected] == states[-1]
    return source


def check():
    fixed_examples()
    rng = Random(5177)
    pool = ("Amt", "balance", "col3", "h", "w", "step_7", "r2", "base", "delta", "units")
    samples = set()
    for width in range(1, 11):
        for _ in range(48):
            names = tuple(rng.sample(pool, width))
            samples.add((names, sample(rng, names)))
    assert len(samples) >= 450


if __name__ == "__main__":
    check()
