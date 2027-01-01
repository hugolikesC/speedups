"""Compare the local reader with a syntax-only reference and numeric probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    statement, = ast.parse(source.strip()).body
    generator, = statement.value.args
    names = tuple(loop.target.id for loop in generator.generators)
    symbols = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def tree(node):
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return ("var", names.index(node.id))
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        return symbols[type(node.op)], tree(node.left), tree(node.right)

    def stop_at(node, unit):
        if isinstance(node, ast.Name):
            return params.get(node.id, int(node.id == unit))
        if isinstance(node, ast.Constant):
            return node.value
        a, b = stop_at(node.left, unit), stop_at(node.right, unit)
        if isinstance(node.op, ast.Add):
            return a + b
        assert isinstance(node.op, ast.Mult)
        return a * b

    bounds = []
    for i, loop in enumerate(generator.generators):
        stop, = loop.iter.args
        offset = stop_at(stop, None)
        coeffs = tuple(stop_at(stop, key) - offset for key in names[:i])
        assert 0 <= offset <= 10**15 and all(0 <= k <= 8 for k in coeffs)
        bounds.append((offset,) + coeffs)
    return tuple(bounds), tree(generator.elt)


def compare(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    before = params.copy()
    expected = reference(source, params)
    result = read(source, params)
    assert params == before
    assert result == expected, (source, params, result, expected)
    assert type(result) is tuple and type(result[0]) is tuple
    assert all(type(row) is tuple and all(type(c) is int for c in row) for row in result[0])


def example(rng, count, variant):
    pool = ("i", "i1", "i_1", "in2", "info", "for3", "range9", "insum", "before", "X")
    names = rng.sample(pool, count)
    a, b, c = names[0], names[-1], names[count // 2]
    weight = "sum_rate"
    params = {weight: rng.choice((-1000000, -8, 0, 47, 1000000))}
    formulas = (
        (a, "-", b, "-", c, "*", weight),
        ("-9", "*", "(", a, "-", weight, "*", "(", c, "+", b, ")", ")"),
        ("(", a, "-", b, ")", "*", "(", c, "+", weight, ")", "*", "-2"),
        ("(", "(", weight, ")", ")"),
        (weight, "-", "-3", "-", a, "*", b, "*", c, "+", "-1"),
        ("0", "*", a, "+", weight, "-", "(", b, "-", c, ")"),
        (weight, "+", a, "*", "(", b, "-", "(", c, "-", a, ")", ")"),
        ("(", weight, "-", a, ")", "*", "(", b, "+", c, ")", "-", a, "*", "-5"),
    )

    def pad(parts):
        return "".join(" " * rng.randrange(3) + part for part in parts)

    def gap():
        return " " * rng.randint(1, 4)

    source = pad(("sum", "(", *formulas[variant % len(formulas)]))
    for i, name in enumerate(names):
        if i == 0:
            if variant % 3 == 0:
                stop = (rng.choice(("0", "93", "1000000000000000")),)
            else:
                params["in_limit"] = rng.randrange(10**15 - 24)
                stop = ("in_limit",) if variant % 3 == 1 else ("21", "+", "in_limit")
        elif variant % 7 == 0:
            stop = (names[i - 1],)
        else:
            terms = []
            for prev in names[:i]:
                factor = rng.randint(1, 7)
                terms.append((prev,) if factor == 1 else (str(factor), "*", prev))
            if variant % 2:
                terms.append((a,))
            if variant % 3:
                params["range_add"] = 31
                terms.append(("range_add",))
            terms.append((str(rng.randint(0, 12)),))
            rng.shuffle(terms)
            stop = tuple(t for term in terms for t in ("+", *term))[1:]
        source += gap() + "for" + gap() + name + gap() + "in" + gap() + "range"
        source += pad(("(", *stop, ")"))
    return source + pad((")",)) + gap(), params


def check():
    fixed = (
        ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}),
        ("sum(-1000000 for info in range(0))", {}),
        ("sum(0-0*0-(-0-0) for i in range(1))", {}),
        ("sum(a*b*c*d*e for a in range(1) for b in range(a) for c in range(b+a)"
         " for d in range(a+2*c+b) for e in range(d+b+c+a+2))", {}),
        (" sum ( incoming--7*before+-2 for    before   in range ( in_range )"
         "  for incoming    in   range ( 2*before+6*before+5 ) )  ", {"in_range": 14}),
        ("sum(x for x in range(inc+inc+3))".ljust(800), {"inc": 41}),
        ("sum(" + " - ".join(str(i) for i in range(21)) + " for p in range(9))", {}),
        ("sum((((range_for_in_sum))) for range_for_in_sum in range(5))", {}),
        ("sum((a-1)*(b*-3-(a-2)) for a in range(0) for b in range(8*a+0))", {}),
    )
    for source, params in fixed:
        compare(source, params)
    rng = Random(939)
    for count in range(1, 6):
        for variant in range(80):
            compare(*example(rng, count, variant))
    print("Passed 400 generated cases and", len(fixed), "fixed cases")


if __name__ == "__main__":
    check()
