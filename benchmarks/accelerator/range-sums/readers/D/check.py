"""Compare the range reader with Python syntax trees on valid inputs."""

import ast
import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def stop_value(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    a = stop_value(node.left, env)
    b = stop_value(node.right, env)
    if isinstance(node.op, ast.Add):
        return a + b
    assert isinstance(node.op, ast.Mult)
    return a * b


def tree(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        return -node.operand.value
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return op, tree(node.left, env), tree(node.right, env)


def reference(source, params):
    total = ast.parse(source.strip()).body[0].value
    generator = total.args[0]
    env = params.copy()
    targets, rows = [], []
    for clause in generator.generators:
        # Sample each affine bound at zero and on the unit vectors.
        stop = clause.iter.args[0]
        base = stop_value(stop, env)
        row = [base]
        for name in targets:
            env[name] = 1
            row.append(stop_value(stop, env) - base)
            env[name] = 0
        rows.append(tuple(row))
        targets.append(clause.target.id)
        env[clause.target.id] = 0
    for i, name in enumerate(targets):
        env[name] = ("var", i)
    return tuple(rows), tree(generator.elt, env)


def compare(got, expected):
    assert type(got) is type(expected), (got, expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            compare(a, b)
    else:
        assert got == expected, (got, expected)


def check(source, params):
    assert len(source) <= 800 and source.isascii() and source.isprintable()
    original = params.copy()
    expected = reference(source, params)
    compare(read(source, params), expected)
    assert params == original


def sample(rng, count):
    def gap():
        return rng.choice(("", "", " ", "  "))

    def group(text):
        return "(" + gap() + text + gap() + ")"

    def operator(op):
        return gap() + op + gap()

    names = rng.sample(("i", "i0", "i_0", "I0", "info", "for2", "sum1", "rangeI"), count)
    params = {"summary": rng.randint(-1_000_000, 1_000_000)}
    expr = "summary"
    # At most five variable occurrences, even in an all-product expression.
    for _ in range(rng.randrange(6)):
        atom = rng.choice(names + ["0", "-0", "-12", "1000000", "summary"])
        if rng.randrange(2):
            atom = group(atom)
        if rng.randrange(2):
            expr = group(expr)
        op = operator(rng.choice("+-*"))
        expr = expr + op + atom if rng.randrange(2) else atom + op + expr

    for i, name in enumerate(names):
        terms = []
        for earlier in names[:i]:
            k = rng.randrange(9)
            if k > 1 and rng.randrange(2):
                terms.append(earlier)
                k -= 1
            if k:
                terms.append(earlier if k == 1 else str(k) + operator("*") + earlier)
        if rng.randrange(2):
            params["in_range"] = rng.randrange(1000)
            terms.append("in_range")
        if not terms or rng.randrange(2):
            terms.append(str(rng.randrange(500)))
        rng.shuffle(terms)
        stop = operator("+").join(terms)
        expr += gap() + " for " + gap() + name + gap() + " in " + gap()
        expr += "range" + gap() + group(stop)
    return gap() + "sum" + gap() + group(expr) + gap(), params


def main():
    check("sum((i-j+1)*c for i in range(n) for j in range(i + 1))",
          {"c": -3, "n": 10**12})
    check("sum(0*0*0-0--1000000*-2+0 for i in range(0))", {})
    check("sum((i-i-i)*(i-(i-i)) for i in range(1000000000000000))", {})
    check("  sum ( (0)  for  Before  in  range ( 0 ) )".ljust(800), {})
    check("sum ( a-b*c*d-e+p for a in range(n) for b in range(a) "
          "for c in range(2*b+6*a+1+b+2*a) for d in range(b+3) "
          "for e in range(d+1+c+b+a+p+p) )", {"n": 10**15, "p": 0})
    check("sum(-7*in1--2+for_1 for in1 in range(K) for for_1 in range(8*in1))",
          {"K": 1})
    full = "x"
    for _ in range(5):
        full = "(" + full + "+" + full + ")"
    check("sum(" + full + " for x in range(7))", {})
    deep = "x"
    for _ in range(23):
        deep = "(1-" + deep + ")"
    check("sum(" + deep + " for x in range(1))", {})
    rng = Random(908317)
    for count in range(1, 6):
        for _ in range(100):
            check(*sample(rng, count))
    print("Passed 8 fixed examples and 500 generated expressions.")


if __name__ == "__main__":
    main()
