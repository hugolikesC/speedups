"""Independent AST checks for the arithmetic reader."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, comparisons):
    query = ast.parse(source.strip(" "), mode="eval").body
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    gen, = query.args
    names = []
    positions = {}
    edges = []
    # Direct and transposed symbols, indexed by the syntactic direction.
    operators = {ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
                 ast.Lt: ("<", ">"), ast.Gt: (">", "<"),
                 ast.LtE: ("<=", ">="), ast.GtE: (">=", "<=")}
    for i, clause in enumerate(gen.generators):
        variable = clause.target.id
        names.append(clause.iter.id)
        positions[variable] = i
        if clause.ifs:
            test, = clause.ifs
            a, b = test.left, test.comparators[0]
            pair = operators[type(test.ops[0])]
            backwards = positions[a.value.id] == i
            comparisons.add((pair[0], backwards))
            if backwards:
                a, b = b, a
            assert positions[b.value.id] == i
            edges.append((positions[a.value.id], a.slice.value, pair[backwards], b.slice.value))
        elif i:
            edges.append((0, 0, "*", 0))

    arithmetic = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def lower(node):
        if isinstance(node, ast.Subscript):
            return "col", positions[node.value.id], node.slice.value
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            return -node.operand.value
        return arithmetic[type(node.op)], lower(node.left), lower(node.right)

    return (tuple(names), tuple(edges), lower(gen.elt)), ast.dump(gen.elt)


def same_types(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for part, ref in zip(actual, expected):
            same_types(part, ref)


def bounds(expr):
    if type(expr) is int or expr[0] == "col":
        return 1, 1, 1
    op, left, right = expr
    a, d, p = bounds(left)
    b, e, q = bounds(right)
    return 1 + a + b, 1 + max(d, e), p * q if op == "*" else p + q


def examples():
    yield "sum(0 for x in X)"
    yield "   sum   (  -  1000000   for  row   in  Units  )   "
    yield "sum((a[0]-a[1]-a[2]*-3*-4)--9 for a in A)"
    yield "sum((v[0] + 2)*(v[1]-v[2]*v[3])for v in Orders)"
    yield "sum(-0 + 1 * 2 * 3 - 4 - 5 + 6 for row in Rows)"
    yield "sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])"
    yield "sum(sum[0]for sum in forItems for item in Data if sum[0]!=item[2])"
    yield ("sum((lastfor [ 1 ]-beforefor   [ 2 ])for beforefor in abcfor "
           "for lastfor in more if lastfor [ 3 ]<=beforefor [0]for z in last)")
    yield ("sum(y[3] * (x[1] - z[1]) for x in X for y in Y "
           "for z in Z if z[0]==y[3]for u in U if x[0] != u[3])")
    yield "sum(" + "*".join(["(a[1]+a[0])"] * 6) + " for a in A)"
    yield "sum(" + "-".join(["v[1]"] * 32) + " for v in V)"
    blocks = ["(" + "*".join(["x[1]"] * 8) + ")"] * 6
    yield "sum(" + "*".join(blocks) + " for x in X)"
    yield "sum(" + "(" * 150 + "z[0]" + ")" * 150 + " for z in Z)"
    head = "sum(forfor"
    tail = "[1] + X[2] for X in Orders for forfor in Table if X[1]>=forfor[3])"
    yield head + " " * (1024 - len(head) - len(tail)) + tail
    yield ("sum(h[3]-a[0] for a in A for b in B for c in C for d in D "
           "for e in E for f in F for g in G for h in H)")
    yield ("sum((g[1]-b[2])*(a[0]+h[3])for a in A for b in B if a[0]==b[1]"
           "for c in C if c[2]!=a[3]for d in D if c[0]<d[1]for e in E if e[2]<=b[0]"
           "for f in F if f[3]>d[0]for g in G if d[2]>=g[2]for h in H if h[1]==f[0])")
    for op in ("<", "<=", ">", ">=", "==", "!="):
        for a, b in (("xfor", "yfor"), ("yfor", "xfor")):
            query = ("sum((z[0]+xfor   [3]-yfor  [1])for xfor in Tfor for yfor in S if "
                     + a + " [ 2 ]" + op + b + "[  3 ]for z in Z if z[1]==xfor[2])")
            yield query.ljust(1024)



def varied():
    rng = Random(63151)
    rows = ("idfor", "ifRate", "for2", "k__9", "a1", "R", "r", "end_for")
    tables = ("Sales", "Itemsfor", "Lots2", "forRows", "a1_", "Q", "q", "of")
    ops = ("==", "!=", "<", "<=", ">", ">=")

    def gap():
        return " " * rng.randrange(3)

    def field(name):
        return name + gap() + "[" + gap() + str(rng.randrange(4)) + gap() + "]"

    def expr(level, count):
        if level and rng.randrange(6):
            left = expr(level - 1, count)
            right = expr(level - 1, count)
            part = left + gap() + rng.choice("+-*") + gap() + right
            if rng.randrange(2):
                return "(" + gap() + part + gap() + ")"
            return part
        if rng.randrange(3):
            return field(rows[rng.randrange(count)])
        value = rng.choice((0, 1, 1000000, rng.randint(2, 999999)))
        return rng.choice(("", "-" + gap())) + str(value)

    for i in range(512):
        count = 1 + i % 8
        text = gap() + "sum" + gap() + "(" + gap() + expr(3, count)
        for j in range(count):
            text += " " + gap() + "for " + gap() + rows[j] + " " + gap()
            text += "in " + gap() + tables[j]
            if j and rng.randrange(4):
                a, b = field(rows[j]), field(rows[rng.randrange(j)])
                if rng.randrange(2):
                    a, b = b, a
                text += " " + gap() + "if " + gap() + a + gap() + rng.choice(ops) + gap() + b
        yield text + gap() + ")" + gap()


def main():
    signatures = set()
    comparisons = set()
    lengths = set()
    sizes = []
    checked = 0
    for suite in (examples(), varied()):
        for source in suite:
            assert source.isascii() and len(source) <= 1024
            expected, signature = reference(source, comparisons)
            actual = parse(source)
            assert actual == expected, (source, actual, expected)
            same_types(actual, expected)
            sizes.append(bounds(expected[2]))
            signatures.add(signature)
            lengths.add(len(expected[0]))
            checked += 1
    assert comparisons == {(op, rev) for op in ("==", "!=", "<", "<=", ">", ">=")
                           for rev in (True, False)}
    assert lengths == set(range(1, 9))
    assert tuple(map(max, zip(*sizes))) == (95, 32, 64)
    assert len(signatures) >= 250
    print(checked, "queries passed with", len(signatures), "distinct arithmetic trees")


if __name__ == "__main__":
    main()
