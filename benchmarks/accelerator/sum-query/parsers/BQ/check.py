"""Use Python's syntax trees solely as an independent query oracle."""

import ast
import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, covered):
    assert source.isascii() and len(source) <= 1024
    tree = ast.parse(source.strip(), mode="eval").body
    assert isinstance(tree, ast.Call) and tree.func.id == "sum"
    gen, = tree.args
    names = tuple(clause.iter.id for clause in gen.generators)
    slots = {clause.target.id: i for i, clause in enumerate(gen.generators)}
    assert len(names) == len(slots) <= 8 and not set(names).intersection(slots)
    symbols = {ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
               ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
               ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!=")}
    edges = []
    for child, clause in enumerate(gen.generators[1:], 1):
        if not clause.ifs:
            edges.append((0, 0, "*", 0))
            continue
        relation, = clause.ifs
        left, right = relation.left, relation.comparators[0]
        endpoints = [(slots[x.value.id], x.slice.value) for x in (left, right)]
        backward = endpoints[0][0] == child
        pair = symbols[type(relation.ops[0])]
        covered.add((pair[0], backward))
        (p, a), (q, b) = sorted(endpoints)
        assert p < q == child
        edges.append((p, a, pair[backward], b))

    operators = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def read(node):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and 0 <= node.value <= 1_000_000
            return node.value, 1, 1, 1
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            assert 0 <= node.operand.value <= 1_000_000
            return -node.operand.value, 1, 1, 1
        if isinstance(node, ast.Subscript):
            return ("col", slots[node.value.id], node.slice.value), 1, 1, 1
        op = operators[type(node.op)]
        x, n, dx, tx = read(node.left)
        y, m, dy, ty = read(node.right)
        terms = tx * ty if op == "*" else tx + ty
        return (op, x, y), n + m + 1, max(dx, dy) + 1, terms

    expr, nodes, depth, terms = read(gen.elt)
    assert nodes <= 95 and depth <= 32 and terms <= 64
    return (names, tuple(edges), expr), ast.dump(gen.elt)


def same(actual, expected):
    assert type(actual) is type(expected) and actual == expected, (actual, expected)
    if type(actual) is tuple:
        for a, b in zip(actual, expected):
            same(a, b)


def queries():
    rng = Random(7021)
    names = ("beforefor", "N_in", "ifOnly", "XY4", "v", "leftif", "For", "z_7")
    sources = ("ready", "T3", "ForEach", "rain", "ifSet", "nextfor", "pool_1", "Rows")
    comparisons = ("==", "!=", "<", "<=", ">", ">=")

    def ref(i):
        return (rows[i], "[", str(rng.randrange(4)), "]")

    for k in range(416):
        length = k % 8 + 1
        a0, t0 = (k // 8) % 8, (k // 5) % 8
        rows = names[a0:] + names[:a0]
        tables = sources[t0:] + sources[:t0]
        x = ref(rng.randrange(length))
        y = ref(rng.randrange(length))
        z = ref(length - 1)
        literal = str(k + 1)
        formula = (
            (*x, "-", *y, "-", *z, "+", literal),
            ("(", *x, "-", *y, ")", "*", "(", literal, "+", *z, ")"),
            (*x, "*", "-", literal, "*", *y, "-", "-", "1", "*", *z),
            ("-", literal, "*", "(", *y, "-", "(", *x, "+", *z, ")", ")"),
            ("0", "*", *z, "+", *y, "*", *x, "*", literal),
            (literal,),
            (*x, "*", "(", *y, "-", *z, "*", "(", literal, "-", *x, ")", ")"),
            ("(", "(", *x, ")", ")", "-", "-", literal, "+", *x, "*", *x),
        )[(k // 8) % 8]
        tokens = ["sum", "(", *formula]
        for i in range(length):
            tokens.extend(("for", rows[i], "in", tables[i]))
            mode = (k // 8 + 5 * (i - 1)) % 13
            if i == 0 or mode == 12:
                continue
            a, b = ref(rng.randrange(i)), ref(i)
            if mode >= 6:
                a, b = b, a
            tokens.extend(("if", *a, comparisons[mode % 6], *b))
        tokens.append(")")
        # Separate adjacent words or digits and vary spacing at punctuation.
        pieces = []
        for j, token in enumerate(tokens):
            space = rng.randrange(4) if k % 3 else 0
            if j and (tokens[j - 1][-1].isalnum() or tokens[j - 1][-1] == "_"):
                if token[0].isalnum():
                    space = max(1, space)
            pieces.extend((" " * space, token))
        yield "".join(pieces)


def boundaries():
    yield "sum(0 for a in A)"
    yield "sum( -   0 for a in A )"
    yield "sum( -1000000 - -1000000 + 1000000 for a in A)"
    yield "sum(xfor [ 3 ]for xfor in tfor for yif in Tif if yif [ 2 ] <= xfor [ 0 ])"
    yield "sum((a[0])for a in A for b in B if a[2]!=b[0]for c in C if c[3]>a[1])"
    yield "sum(h[3]-a[0] for a in A for b in B for c in C for d in D for e in E for f in F for g in G for h in H)"
    yield "sum (  x [ 2 ] + X [ 0 ] for  x  in x_ for X in  X_  if  X [ 3 ] < x [ 1 ]  )"
    yield "sum((r[0]-s[3])*t[1] for r in R for s in S for t in T if t[0]<=r[1])"
    yield "sum((r[0]-s[3])*t[1] for t in R for s in S for r in T if t[0]<=r[1])"
    yield "sum((r[0]-s[3])*t[1] for r in R for s in S for t in T if t[0]<=r[1])"
    name = "Start" + "0_" * 110 + "for"
    yield f"sum({name} [2] for {name} in Tin for z_ in Z_ if z_ [1] != {name} [3])"
    yield "sum((0-1)*(0-2)*0 + (5-3-1)*-3 for x in D)"
    yield "sum((a[0]+1)*(a[1]+2)*(a[2]+3)*(a[3]+4)*(a[0]-5)*(a[1]-6) for a in T)"
    yield "sum(" + "-".join(["x[1]"] * 32) + " for x in A)"
    part = "*".join(["x[0]"] * 16)
    yield "sum((" + part + ")+(" + part + ")-(" + part + ") for x in A)"
    tail = "(0 for row in records)"
    yield "sum" + " " * (1024 - 3 - len(tail)) + tail
    for a, b, c in product(("+", "-", "*"), repeat=3):
        yield f"sum(r[0]{a}-42{b}r[2]{c}r[3] for r in T)"
        yield f"sum(r[0]{a}(-42{b}(r[2]{c}r[3])) for r in T)"


def main():
    covered, formulas = set(), set()
    for source in (*queries(), *boundaries()):
        expected, canonical = reference(source, covered)
        try:
            same(parse(source), expected)
        except Exception as error:
            raise AssertionError(source) from error
        formulas.add(canonical)
    assert len(formulas) >= 470
    assert covered == {(op, reverse) for op in ("<", "<=", ">", ">=", "==", "!=")
                       for reverse in (False, True)}
    print(len(formulas), "distinct arithmetic trees verified with all comparison directions.")


if __name__ == "__main__":
    main()
