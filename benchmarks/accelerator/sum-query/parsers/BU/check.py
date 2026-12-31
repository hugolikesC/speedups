"""Cross-check normalized queries using Python's parser as an independent oracle."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(tree):
    gen = tree.body[0].value.args[0]
    names = tuple(loop.iter.id for loop in gen.generators)
    order = {loop.target.id: i for i, loop in enumerate(gen.generators)}
    comparisons = {
        ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
        ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
        ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
    }
    edges = []
    for i, loop in enumerate(gen.generators[1:], 1):
        if not loop.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = loop.ifs
        x, y = test.left, test.comparators[0]
        reverse = order[y.value.id] != i
        if reverse:
            x, y = y, x
        op = comparisons[type(test.ops[0])][reverse]
        edges.append((order[x.value.id], x.slice.value, op, y.slice.value))

    symbols = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def walk(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        if isinstance(node, ast.Subscript):
            return ("col", order[node.value.id], node.slice.value)
        return (symbols[type(node.op)], walk(node.left), walk(node.right))

    return names, tuple(edges), walk(gen.elt)


def check(source, canonical=None):
    assert source.isascii() and len(source) <= 1024
    tree = ast.parse(source.strip())
    want = reference(tree)
    if canonical is not None:
        assert ast.dump(tree) == ast.dump(ast.parse(canonical))
        assert parse(canonical) == want
    assert parse(source) == want, (source, want)
    return ast.dump(tree.body[0].value.args[0].elt)


def spaced(tokens, rng):
    parts = []
    previous_word = False
    for token in tokens:
        word = token.isidentifier() or token.isdecimal()
        gap = rng.randrange(4)
        if previous_word and word:
            gap = max(1, gap)
        parts.extend((" " * gap, token))
        previous_word = word
    return "".join(parts) + "  "


def many_queries():
    rng = Random(80)
    rows = ("a2for", "a2", "a", "a2forB", "inside", "xif", "K9_", "k9_")
    tables = ("Tin", "Tin0", "T", "before", "After_if", "A2", "total", "Unit_")
    ops = ("<", "<=", ">", ">=", "!=", "==")
    directions = set()
    formulas = set()

    def field(i):
        return f"{rows[i]} [ {rng.randrange(4)} ]"

    for serial in range(384):
        size = 1 + serial % 8
        x, y, z = (field(rng.randrange(size)) for _ in range(3))
        k = 200 + serial
        choices = (
            f"{x} - {y} * {z} + {k}",
            f"( {x} - {y} ) * ( {z} + {k} )",
            f"{x} * {y} * {z} * - {k}",
            f"{x} - {y} - {z} - {k}",
            f"{x} - ( {y} - ( {z} - {k} ) )",
            f"- {k} * {x} + 0 * ( {y} + {z} )",
            f"0 - - {k} + {x} * ( ( {y} ) - {x} )",
            f"( ( {k} + {x} ) * {y} - {z} ) * ( {y} + {x} )",
        )
        formula = choices[(serial + serial // 8) % len(choices)]
        tokens = ["sum", "(", *formula.split()]
        for i in range(size):
            tokens.extend(("for", rows[i], "in", tables[i]))
            slot = (serial // 8 + i) % 14
            if i == 0 or slot >= 12:
                continue
            op = ops[slot // 2]
            parent, child = field(rng.randrange(i)), field(i)
            directions.add((op, slot % 2))
            if slot % 2:
                parent, child = child, parent
            tokens.extend(("if", *parent.split(), op, *child.split()))
        tokens.append(")")
        canonical = " ".join(tokens)
        formulas.add(check(spaced(tokens, rng), canonical))
        assert parse(canonical) == parse(spaced(tokens, rng))
    assert len(formulas) == 384 and len(directions) == 12


def boundaries():
    assert parse("sum((x[1]-y[2])*2 for x in orders for y in lots if y[3] > x[0])") == (
        ("orders", "lots"), ((0, 0, "<", 3),),
        ("*", ("-", ("col", 0, 1), ("col", 1, 2)), 2),
    )
    check("sum(0 for a in A)")
    check("sum(- 1000000 for az in A for zb in Z)")
    check("sum(1000000 - -0 - 1 for x in X)")
    check("sum((0+0)*((0-0)*9+2)-3*0-4 for x in X)")
    check("sum((x[2]-(y[3]-z[1]))*z[0]for x in X for y in Y for z in Z if x[3]>=z[0])")
    check("sum((0-1)*(1-0)*0-0 for x in X)")
    check("sum(aa[1]for a in A for aa in B if a[1]==aa[0]for b in C if b[2]!=a[0])")
    check("  sum  ( ( Xfor  [ 1 ] + X [ 2 ] )for X in iffy for Xfor in for3  )  ")
    check("sum((a[0]+1)*(a[1]-2)*(a[2]+3)*(a[3]+4)*(a[1]-5)*(a[2]+6) for a in A)")
    check("sum(" + "x[0]-(" * 31 + "1" + ")" * 31 + " for x in X)")
    left = "+".join(["x[2]"] * 24)
    right = "-".join(["y[1]"] * 24)
    check(f"sum(({left})-({right}) for x in X for y in Y if x[0]<=y[1])")
    prefix = "sum(x[0] for x in "
    check(prefix + "T" * (1023 - len(prefix)) + ")")


if __name__ == "__main__":
    boundaries()
    many_queries()
