"""Compare the reader to numeric probes built without interpreting its text."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def check(source, names, expected):
    assert source.isascii() and 1 <= len(source) <= 1024
    assert 1 <= len(source.splitlines()) <= 12
    matrix = parse(source, names)
    assert type(matrix) is tuple and len(matrix) == len(names)
    for row in matrix:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert matrix == expected, (source, names, matrix, expected)
    return matrix


def expression(rng, names, current, scalar=False):
    # Each template gives text as data and computes ordinary numeric outcomes
    # in parallel for the same initial states. No source is ever run.
    a, b = rng.randint(-2, 2), rng.randint(-5, 5)
    if scalar:
        return f"({a} + {b} - {b})", [a] * len(current[0])
    i, j, k = (rng.randrange(len(names)) for _ in range(3))
    x, y, z = names[i], names[j], names[k]
    u, v, w = current[i], current[j], current[k]
    kind = rng.randrange(7)
    if kind == 0:
        return str(b), [b] * len(u)
    if kind == 1:
        return x, u
    if kind == 2:
        return f"{x}+{a}*{y}-{b}", [p - b + a*q for p, q in zip(u, v)]
    if kind == 3:
        return f"({x} - {y} + {b}) * {a}", [a*(b+p-q) for p, q in zip(u, v)]
    if kind == 4:
        return f"{y} + 3*{x} - {x}*3", v
    if kind == 5:
        return f"({a}-({b}-{b}))*({x}+{y})", [a*p + a*q for p, q in zip(u, v)]
    return f"{z} - ({a}*{x} - ({y} + {b})) * -1", [
        r + a*p - q - b for p, q, r in zip(u, v, w)]


def example(rng, d):
    pool = ("Net", "r2", "x", "x1", "rate_4", "Qty", "q", "y", "y_", "W")
    names = tuple(rng.sample(pool, d))
    probe = [rng.randint(-1000, 1000) for _ in names]
    # Values at the origin, every unit vector and one unrelated signed point.
    current = [[0] + [int(i == j) for j in range(d)] + [probe[i]] for i in range(d)]
    lines = []
    for _ in range(rng.randint(1, 5)):
        op = rng.choice(("=", "=", "+=", "-=", "*=", "pair"))
        if op == "pair" and d > 1:
            i, j = rng.sample(range(d), 2)
            left = f"{names[i]}, {names[j]}"
            if rng.randrange(2):
                lines.append(f"{left} = {names[j]}, {names[i]}")
                current[i], current[j] = current[j], current[i]
            else:
                text, result = expression(rng, names, current)
                lines.append(f"{left}={text},{names[i]}")
                current[i], current[j] = result, current[i]
            continue
        if op == "pair":
            op = "="
        i = rng.randrange(d)
        text, result = expression(rng, names, current, op == "*=")
        lines.append(f"{names[i]} {op} {text}")
        old = current[i]
        if op == "+=":
            result = [x+y for x, y in zip(old, result)]
        elif op == "-=":
            result = [x-y for x, y in zip(old, result)]
        elif op == "*=":
            result = [x*y for x, y in zip(old, result)]
        current[i] = result

    source = "\n".join(lines)
    expected = tuple(tuple(y-row[0] for y in row[1:-1]) + (row[0],) for row in current)
    matrix = check(source, names, expected)
    for row, observed in zip(matrix, current):
        assert sum(a*b for a, b in zip(row, probe)) + row[-1] == observed[-1]
    return source


def boundaries():
    names = ("x", "y")
    check("x += 2\ny += x", names, ((1, 0, 2), (1, 1, 2)))
    check("x, y = x+2, y+x", names, ((1, 0, 2), (1, 1, 0)))
    check("x,y=y,x\ny*= -2\nx -= y\ny = 0", names, ((2, 1, 0), (0, 0, 0)))
    check("x = 0\nx += y\ny *= (5 - 5)\nx -= -3", names, ((0, 1, 3), (0, 0, 0)))
    m = 1_000_000
    check("x,y=-1000000*x+1000000*y-1000000,1000000*x-1000000*y+1000000",
          names, ((-m, m, -m), (m, -m, m)))
    check("x=1000000*1000000*(x-y)-(1000000*1000000-1)*(x-y)",
          names, ((1, -1, 0), (0, 1, 0)))
    variables = tuple(f"slot{i}" for i in range(10))
    reverse = ",".join(variables) + " = " + ",".join(reversed(variables))
    block = "\n".join([reverse] + ["slot0 += 1"] * 11)
    expected = tuple(tuple(int(j == 9-i) for j in range(10)) + (11 if i == 0 else 0,)
                     for i in range(10))
    check(block, variables, expected)
    edge = ("slot0=1000000*(slot0-slot1+slot2-slot3+slot4-slot5+slot6-slot7+slot8-slot9+1)"
            "\nslot9=slot0 * -1")
    alternating = (m, -m) * 5 + (m,)
    middle = tuple(tuple(int(i == j) for j in range(10)) + (0,) for i in range(1, 9))
    check(edge, variables, (alternating,) + middle + (tuple(-v for v in alternating),))


if __name__ == "__main__":
    boundaries()
    rng = Random(5073)
    sources = {example(rng, 1 + i % 10) for i in range(480)}
    assert len(sources) >= 300
    print(f"Passed eight boundary blocks and 480 generated blocks ({len(sources)} distinct).")
