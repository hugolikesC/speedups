"""Compare static query data with an independent Python syntax tree walk."""

import ast
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source):
    query = ast.parse(source.strip()).body[0].value
    generator = query.args[0]
    bindings = {part.target.id: i for i, part in enumerate(generator.generators)}
    names = tuple(part.iter.id for part in generator.generators)

    def field(node):
        return bindings[node.value.id], node.slice.value

    def walk(node):
        if isinstance(node, ast.Subscript):
            return ("col", *field(node))
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        symbol = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return (symbol, walk(node.left), walk(node.right))

    comparisons = {
        ast.Eq: ("==", "=="), ast.NotEq: ("!=", "!="),
        ast.Gt: (">", "<"), ast.GtE: (">=", "<="),
        ast.Lt: ("<", ">"), ast.LtE: ("<=", ">="),
    }
    edges = []
    for i, part in enumerate(generator.generators[1:], 1):
        if not part.ifs:
            edges.append((0, 0, "*", 0))
            continue
        test, = part.ifs
        left = field(test.left)
        right = field(test.comparators[0])
        (parent, a), (child, b) = sorted((left, right))
        assert child == i and parent < i
        symbol = comparisons[type(test.ops[0])][left[0] == child]
        edges.append((parent, a, symbol, b))

    return (names, tuple(edges), walk(generator.elt)), ast.dump(generator.elt)


def variations():
    # Only the input strings vary. No query is run as Python code.
    a, b, c, d, e = "A2for [ 0 ]", "-  13", "IFx[2]", "inbox[3]", "A2for[1]"
    symbols = ("==", "!=", "<", "<=", ">", ">=")
    number = 0
    for p, q, r, s in product("+-*", repeat=4):
        formulas = (
            f"{a}{p}{b}{q}{c}{r}{d}{s}{e}",
            f"({a}{p}{b}){q}({c}{r}{d}){s}{e}",
            f"{a}{p}({b}{q}({c}{r}({d}{s}{e})))",
            f"(({a}{p}{b}){q}{c}){r}({d}{s}{e})",
            f"({a}{p}({b}{q}{c})){r}{d}{s}{e}",
        )
        for formula in formulas:
            cmp = symbols[number % 6]
            left, right = "IFx [3]", "A2for [ 2 ]"
            if (number // 6) % 2:
                left, right = right, left
            tail = ("", " if A2for[0]!=inbox[1]", " if inbox[2] >= IFx[0]")[number % 3]
            yield (f"sum ( {formula}for  A2for   in  Keysfor   for IFx in Bin  "
                   f"if {left}{cmp}{right}for inbox in Last{tail} )")
            number += 1


def boundaries():
    yield "sum(0 for x in X)"
    yield "sum(-0 for x in X)"
    yield "sum(1000000 for row in rows)"
    yield "sum(- 1000000 for entry in log)"
    yield "sum(0*0-0+0*8- -0 for s in S)"
    yield "sum(1--7* -4-2-9 for z in Z)"
    yield "sum(x[0]for x in X)"
    yield "sum( (((((w[1])))))for w in W)"
    yield "sum((a[1]-b[0])*(b[1]-(a[0]-a[2])) for a in A for b in B)"
    yield "sum(for_if[0] for for_if in in_for for in_ in if_ if for_if[1] < in_[2])"
    yield ("  sum  (  Xfor  [ 2 ] * Xfor   [  3 ]   for   Xfor   in  Yfor"
           "   for   xfor  in   yfor   if  xfor [ 0 ]   >= Xfor [3 ]   )  ")
    yield ("sum(R7[3] * R0[2] + R1[1] for R0 in T0 for R1 in T1 if R1[2] == R0[3]"
           "for R2 in T2 for R3 in T3 if R2[3] < R3[1] for R4 in T4 if R4[1] != R0[0]"
           " for R5 in T5 if R5[3] <= R1[0]for R6 in T6 if R4[1]>=R6[3]"
           " for R7 in T7 if R7[0] > R2[1])")
    yield "sum(" + "-".join(["p[0]"] * 32) + " for p in P)"
    group = "(" + "*".join(["p[1]"] * 16) + ")"
    yield "sum(" + "+".join([group] * 3) + " for p in P)"
    yield "sum(" + "*".join(["(p[0] - p[1])"] * 6) + " for p in P)"
    short = "sum(a0for [0]for a0for in A)"
    yield short.replace(" [", " " * (1025 - len(short)) + "[")


def main():
    sample = ("sum((D[1]+A[2])*-3 for A in Orders for B in Box if B[3]>A[0] "
              "for C in Cargo for D in Deals if B[0]<=D[1])")
    assert parse(sample) == (
        ("Orders", "Box", "Cargo", "Deals"),
        ((0, 0, "<", 3), (0, 0, "*", 0), (1, 0, "<=", 1)),
        ("*", ("+", ("col", 3, 1), ("col", 0, 2)), -3),
    )
    inputs = [sample, *variations(), *boundaries()]
    trees = set()
    for source in inputs:
        assert source.isascii() and len(source) <= 1024
        expected, tree = reference(source)
        trees.add(tree)
        actual = parse(source)
        assert actual == expected, (source, actual, expected)
    assert len(trees) >= 250
    assert len(inputs[-1]) == 1024
    assert parse(sample) == reference(sample)[0]
    print(f"Checked {len(inputs)} queries and {len(trees)} distinct arithmetic trees.")


if __name__ == "__main__":
    main()
