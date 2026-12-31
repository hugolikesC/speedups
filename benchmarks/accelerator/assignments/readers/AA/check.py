"""Check the affine reader using numeric samples built alongside the test text."""

import ast
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


LABELS = ("x", "X", "stock_2", "Bin5", "unit", "a1", "a10", "Q", "Q0", "net")


def verify(source, names, expected):
    assert len(source) <= 1024 and source.isascii()
    # Syntax check only. The expected numbers never come from this tree.
    assert 1 <= len(ast.parse(source).body) <= 12
    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == len(names)
    for row in actual:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1000000 for x in row)
    assert actual == expected, (source, names, actual, expected)


def matrix(names, samples):
    # Last sample is the all-zero input, preceded by the unit vectors.
    result = []
    for name in names:
        row = samples[name]
        result.append(tuple(x - row[-1] for x in row[:-1]) + (row[-1],))
    return tuple(result)


def expression(rng, names, samples, scalar):
    a, b = rng.choice(names), rng.choice(names)
    left, right = samples[a], samples[b]
    k = rng.randint(-2, 2)
    c = rng.randint(-5, 5)
    kind = rng.randrange(2 if scalar else 9)
    if kind == 0:
        return str(k), (k,) * len(left)
    if kind == 1:
        return f"({k} - -1) * (2-3)", (-(k + 1),) * len(left)
    if kind == 2:
        return a, left
    if kind == 3:
        return f"{a} - {k} * {b} + {c}", tuple(x - k * y + c for x, y in zip(left, right))
    if kind == 4:
        return f"({a}-{b})*({k}+1)", tuple((k + 1) * (x - y) for x, y in zip(left, right))
    if kind == 5:
        return f"{k}*{a} - {a}*{k} + {b}", right
    if kind == 6:
        return f"({a} + {c}) * -2", tuple(-2 * (x + c) for x in left)
    if kind == 7:
        return f"(({a})) - ({b} - {c})", tuple(x - y + c for x, y in zip(left, right))
    return f"{c} + {k} * ({a} + {b})", tuple(c + k * (x + y) for x, y in zip(left, right))


def synthetic_cases():
    rng = Random(4075)
    distinct = set()
    for trial in range(480):
        width = trial % len(LABELS) + 1
        names = tuple(rng.sample(LABELS, width))
        samples = {name: tuple(int(i == j) for j in range(width + 1))
                   for i, name in enumerate(names)}
        lines = []
        for _ in range(rng.randint(1, 5)):
            op = rng.choice(("=", "+=", "-=", "*=", "pair", "swap"))
            if width == 1 and op in ("pair", "swap"):
                op = "="
            if op in ("pair", "swap"):
                a, b = rng.sample(names, 2)
                if op == "swap":
                    lines.append(f"{a}, {b} = {b}, {a}")
                    samples[a], samples[b] = samples[b], samples[a]
                else:
                    text_a, result_a = expression(rng, names, samples, False)
                    text_b, result_b = expression(rng, names, samples, False)
                    lines.append(f"{a},{b} = {text_a}, {text_b}")
                    samples[a], samples[b] = result_a, result_b
            else:
                target = rng.choice(names)
                text, result = expression(rng, names, samples, op == "*=")
                lines.append(f"{target} {op} {text}")
                pairs = zip(samples[target], result)
                if op == "+=":
                    result = tuple(x + y for x, y in pairs)
                elif op == "-=":
                    result = tuple(x - y for x, y in pairs)
                elif op == "*=":
                    result = tuple(x * y for x, y in pairs)
                samples[target] = result
            assert all(abs(x) <= 1000000 for row in matrix(names, samples) for x in row)
        source = "\n".join(lines)
        if trial % 2:
            source = source.replace(" ", "")
        distinct.add((source, names))
        verify(source, names, matrix(names, samples))
    assert len(distinct) >= 300
    return len(distinct)


def edges():
    xy = ("x", "y")
    verify("x += 2\ny += x", xy, ((1, 0, 2), (1, 1, 2)))
    verify("x, y = x+2, y+x", xy, ((1, 0, 2), (1, 1, 0)))
    verify("x, y = y, x\ny -= x\nx *= -2*(-3+1)", xy, ((0, 4, 0), (1, -1, 0)))
    verify("x=0\ny=x\nx+=y\nx=3--2", xy, ((0, 0, 5), (0, 0, 0)))
    verify("x -= x - (y + -3)\ny *= (3 - 3)", xy, ((0, 1, -3), (0, 0, 0)))
    verify("x=" + " " * 1020 + "-3", ("x",), ((0, -3),))
    verify("\n".join(["x+=-1", "x-=-1"] * 6), ("x",), ((1, 0),))

    # Individual products exceed the final coefficient bound by many orders.
    verify("x=(1000000*1000000*1000000)*(x+7)-(x+7)*(1000000*1000000*1000000)+y\ny=0--3*x",
           xy, ((0, 1, 0), (0, 3, 0)))

    # Every position simultaneously reaches a signed limit, including the offset.
    terms = "".join(("-" if j % 2 == 0 else "+") + "1000000*" + name
                    for j, name in enumerate(LABELS))
    identity = tuple(tuple(int(i == j) for j in range(11)) for i in range(10))
    first = (-1000000, 1000000) * 5 + (-1000000,)
    verify("x=" + terms + "-1000000", LABELS, (first,) + identity[1:])
    rotated = LABELS[1:] + LABELS[:1]
    verify(",".join(LABELS) + "=" + ",".join(rotated), LABELS, identity[1:] + identity[:1])


if __name__ == "__main__":
    edges()
    print("Checked ten boundary blocks and", synthetic_cases(), "distinct sampled blocks.")
