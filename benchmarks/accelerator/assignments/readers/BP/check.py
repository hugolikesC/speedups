"""Compare the affine reader with independently calculated numeric probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def check(source, names, expected):
    actual = parse(source, names)
    assert type(actual) is tuple and len(actual) == len(names)
    for row in actual:
        assert type(row) is tuple and len(row) == len(names) + 1
        assert all(type(v) is int and abs(v) <= 1000000 for v in row)
    assert actual == expected, (source, names, actual, expected)


def initial(names):
    # Store the values of each variable at zero and at each unit input.
    return {name: tuple(int(i == j) for j in range(-1, len(names)))
            for i, name in enumerate(names)}


def matrix(names, probes):
    result = []
    for name in names:
        offset, *units = probes[name]
        row = tuple(x - offset for x in units) + (offset,)
        assert all(abs(v) <= 1000000 for v in row)
        result.append(row)
    return tuple(result)


def syntax_size(node):
    """Count grammar nodes and verify that each product has a scalar side."""
    if isinstance(node, ast.Name):
        return 1, 1, False
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1000000
        return 1, 1, True
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        syntax_size(node.operand)
        return 2, 2, True
    assert isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult)
    a, h, left = syntax_size(node.left)
    b, k, right = syntax_size(node.right)
    if isinstance(node.op, ast.Mult):
        assert left or right
    return 1 + a + b, 1 + max(h, k), left and right


def check_syntax(source):
    statements = ast.parse(source).body
    assert source.isascii() and len(source) <= 1024 and 1 <= len(statements) <= 12
    count = 0
    for line in statements:
        values = line.value.elts if isinstance(line.value, ast.Tuple) else (line.value,)
        for expr in values:
            size, depth, scalar = syntax_size(expr)
            assert size <= 48 and depth <= 16
            if isinstance(line, ast.AugAssign) and isinstance(line.op, ast.Mult):
                assert scalar
            count += size
    assert count <= 200


def check_literals(pool):
    count = 0
    for d in range(1, len(pool) + 1):
        names = pool[:d]
        for name in names:
            for op in ("=", "+=", "-=", "*="):
                for k in (-1000000, -1, 0, 19, 1000000):
                    probes = initial(names)
                    before = probes[name]
                    if op == "=":
                        probes[name] = (k,) * (d + 1)
                    elif op == "+=":
                        probes[name] = tuple(x + k for x in before)
                    elif op == "-=":
                        probes[name] = tuple(x - k for x in before)
                    else:
                        probes[name] = tuple(x * k for x in before)
                    check(f"{name} {op}  {k}", names, matrix(names, probes))
                    count += 1
    assert count == 1100


def term(rng, names, values):
    # Each text fragment has a numerical construction independent of the
    # reader. Only the variable values and small integers enter the oracle.
    a, b = rng.choice(names), rng.choice(names)
    x, y = values[a], values[b]
    k, h = rng.randint(-3, 3), rng.randint(-3, 3)
    kind = rng.randrange(10)
    if kind == 0:
        return a, x
    if kind == 1:
        return str(k), (k,) * len(x)
    if kind == 2:
        return f"{a}+{b}*{k}", tuple(p + q*k for p, q in zip(x, y))
    if kind == 3:
        return f"{a}-{k}-{b}", tuple(p - k - q for p, q in zip(x, y))
    if kind == 4:
        return f"{k}*({a}-{b})+{h}", tuple(k*(p - q) + h for p, q in zip(x, y))
    if kind == 5:
        return f"({k} - {h}) * ({a} + {h})", tuple((k - h)*(p + h) for p in x)
    if kind == 6:
        return f"{a}*-2-{b}*-3+{h}", tuple(3*q - 2*p + h for p, q in zip(x, y))
    if kind == 7:
        return f"({a}-{b})*({k}-({h}-1))", tuple((p-q)*(k-h+1) for p, q in zip(x, y))
    if kind == 8:
        return f"{k}*({a}+({b}-{a}))-{k}*{b}+{a}", x
    return f"(-3-{k})*({h}-({a}+{b}))", tuple((3+k)*(p+q-h) for p, q in zip(x, y))


def check_blocks(pool):
    rng = Random(70721)
    distinct = set()
    for _ in range(512):
        names = tuple(rng.sample(pool, rng.randint(1, len(pool))))
        probes = initial(names)
        lines = []
        for _ in range(rng.randint(2, 4)):
            if len(names) > 1 and rng.randrange(3) == 0:
                targets = rng.sample(names, rng.randint(2, min(3, len(names))))
                pending = [term(rng, names, probes) for _ in targets]
                lines.append(", ".join(targets) + " = " + ", ".join(t[0] for t in pending))
                for name, (_, answers) in zip(targets, pending):
                    probes[name] = answers
            else:
                name = rng.choice(names)
                op = rng.choice(("=", "+=", "-=", "*="))
                old = probes[name]
                if op == "*=":
                    k, h = rng.randint(-3, 3), rng.randint(-3, 3)
                    text = f"({k} - {h})"
                    probes[name] = tuple(p * (k - h) for p in old)
                else:
                    text, answers = term(rng, names, probes)
                    if op == "=":
                        probes[name] = answers
                    elif op == "+=":
                        probes[name] = tuple(p + q for p, q in zip(old, answers))
                    else:
                        probes[name] = tuple(p - q for p, q in zip(old, answers))
                lines.append(name + op + text)
            expected = matrix(names, probes)
        source = "\n".join(lines)
        check_syntax(source)
        distinct.add((source, names))
        check(source, names, expected)
    assert len(distinct) >= 500


def check_boundaries(pool):
    names = ("x", "y")
    check("x+=2\ny+=x", names, ((1, 0, 2), (1, 1, 2)))
    check("x,y=x+2,y+x", names, ((1, 0, 2), (1, 1, 0)))
    check("x,y=y,x\nx*=0\ny-=x\nx=-19", names, ((0, 0, -19), (1, 0, 0)))
    check("x = x--7*-2-y\ny += -3*-4*2", names, ((1, -1, -14), (0, 1, 24)))
    check("x = (x*-2 + -3) * (-2 - -5) - -7", names, ((-6, 0, -2), (0, 1, 0)))
    check("x=65536*65536*y-(65536*(65536*y))+x", names,
          ((1, 0, 0), (0, 1, 0)))
    check("x,y=-1000000*x+1000000*y-1000000,1000000*x-1000000*y+1000000",
          names, ((-1000000, 1000000, -1000000), (1000000, -1000000, 1000000)))
    # Intermediate products exceed a hundred bits before exact cancellation.
    check("x=1000000*1000000*1000000*1000000*1000000*1000000*x"
          "-x*(1000000*1000000*1000000)*(1000000*1000000*1000000)-y",
          names, ((0, -1, 0), (0, 1, 0)))
    check("x = 5\ny *= (2 - 2)\nx -= 5\ny = x + (y * -3)",
          names, ((0, 0, 0), (0, 0, 0)))
    check("x+=-0\ny=(x--1)*(-2+-2)-(-4*x)", names, ((1, 0, 0), (0, 0, -4)))
    # Six left-associated sums each reach depth sixteen, with no drift.
    deep = "\n".join(["x+=" + "+".join(["x-x"] * 8)] * 6)
    check_syntax(deep)
    check(deep, names, ((1, 0, 0), (0, 1, 0)))
    wide = "x" + " " * 1013 + ",y = y,x+1"
    assert len(wide) == 1024
    check(wide, names, ((0, 1, 0), (1, 0, 1)))
    left = ",".join(pool)
    right = ",".join(reversed(pool))
    check(left + "=" + right, pool, tuple(reversed(matrix(pool, initial(pool)))))
    check("\n".join(("x,y=y,x", "x+=1") * 6), names, ((1, 0, 3), (0, 1, 3)))


if __name__ == "__main__":
    fields = ("x", "x9", "X", "x_9", "y", "v2", "q", "qty", "r", "z0")
    check_literals(fields)
    check_blocks(fields)
    check_boundaries(fields)
