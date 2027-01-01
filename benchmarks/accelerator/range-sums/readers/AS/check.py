"""Compare the direct scan with an independent syntax-tree reader."""

import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reader import read


def reference(source, params):
    tree = ast.parse(source.strip()).body[0].value.args[0]
    positions = {}
    bounds = []

    def affine(node):
        width = len(positions) + 1
        if isinstance(node, ast.Constant):
            return (node.value,) + (0,) * (width - 1)
        if isinstance(node, ast.Name):
            if node.id in params:
                return (params[node.id],) + (0,) * (width - 1)
            col = positions[node.id] + 1
            return tuple(int(k == col) for k in range(width))
        if isinstance(node.op, ast.Mult):
            return tuple(node.left.value * x for x in affine(node.right))
        assert isinstance(node.op, ast.Add)
        return tuple(x + y for x, y in zip(affine(node.left), affine(node.right)))

    def expression(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return ("var", positions[node.id])
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return op, expression(node.left), expression(node.right)

    for clause in tree.generators:
        row = affine(clause.iter.args[0])
        assert 0 <= row[0] <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        bounds.append(row)
        positions[clause.target.id] = len(positions)
    return tuple(bounds), expression(tree.elt)


def examples():
    yield "sum((i-j+1)*c for i in range(n) for j in range(i + 1))", {"c": -3, "n": 10**12}
    yield "   sum  (  -1000000  for   Unit_9   in  range (  0  )  )   ", {}
    yield "sum(i for i in range(1000000000000000))", {}
    yield "sum(0-0*0*0--0 for i in range(1))", {}
    yield "sum(1 - -2 * -3 - (-4 - -5) for I in range(1) for i in range(I))", {}
    yield "sum((a*b*c*d*e) for a in range(7) for b in range(2*a) for c in range(a+b) for d in range(c) for e in range(a+d+1))", {}
    yield "sum(0*z*(z-1) for z in range(low+high+1))", {"low": 0, "high": 10**15-1}
    yield "sum(i-i-1+i-(i-i) for i in range(0+0+0))", {}
    yield "sum(in_for+for_in+sum_range for in_for in range(for_in) for sum_range in range(in_for+2*in_for))", {"for_in": 8}
    yield "sum(" + "(" * 150 + "((x))" + ")" * 150 + " for x in range(0))", {}
    yield "sum(z for z in range(3))".ljust(800), {}
    # Balanced addition gives 32 leaves and 31 binary nodes.
    full = "a"
    for _ in range(5):
        full = "(" + full + "+" + full + ")"
    yield "sum(" + full + " for a in range(12))", {}
    yield "sum(" + "v-" * 23 + "v for v in range(5))", {}
    yield "sum(" + "*".join(["v"] * 9) + " for v in range(5))", {}

    identifiers = ("forage", "within1", "range_in", "sumfor", "In2")
    for count in range(1, 6):
        for sample in range(84):
            turn = sample % 5
            names = (identifiers[turn:] + identifiers[:turn])[:count]
            a, b, c = names[0], names[count // 2], names[-1]
            k = str(100 * count + sample)
            body = (
                f"{a}-{b}*({c}+rate)*-{k}",
                f"(({a}))*(({b})-(({c})-(-{k})))+(rate)",
                f"{a}*{b}*{c}-{k}-rate*0",
                f"rate*({a}--{k})-({b}-({c}+1))",
                f"({a}+{k})*({b}-{c})*(rate+{a})",
                f"0*({a}*({b}+({c}-{k})))-0*rate",
                f"rate+{a}--{k}*{b}+0-({c}*0)",
                f"(({a}+rate)*({b}-{c}))+0-{k}",
            )[sample % 8]
            params = {"rate": (-10**6, -1, 0, 1, 10**6)[sample % 5],
                      "initial": (sample * 31) % 103}
            gap = " " * ((sample // 3) % 3)
            sep = " " * (1 + sample % 3)
            body = body.replace("+", gap + "+" + gap).replace("*", gap + "*" + gap)
            text = gap + "sum" + gap + "(" + sep + body
            for i, name in enumerate(names):
                if i == 0:
                    terms = ["initial"] if sample % 2 else ["3", "initial", "9"]
                else:
                    terms = [str(sample % 13), "initial"]
                    for j, prev in enumerate(names[:i]):
                        choice = (sample + i + j) % 5
                        if choice == 0:
                            terms.extend([prev, "7*" + prev])
                        elif choice == 1:
                            terms.append("8*" + prev)
                        elif choice == 2:
                            terms.extend(["2*" + prev, "3*" + prev, "3*" + prev])
                        elif choice == 3:
                            terms.append(prev)
                    pivot = sample % len(terms)
                    terms = terms[pivot:] + terms[:pivot]
                stop = (gap + "+" + gap).join(terms).replace("*", gap + "*" + gap)
                text += sep + "for" + sep + name + sep + "in" + sep
                text += "range" + gap + "(" + gap + stop + gap + ")"
            yield text + gap + ")" + sep, params


def compare(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            compare(a, b)
    else:
        assert actual == expected


def main():
    seen = set()
    for source, params in examples():
        assert source.isascii() and source.isprintable() and len(source) <= 800
        assert source not in seen
        seen.add(source)
        saved = params.copy()
        expected = reference(source, params)
        compare(read(source, params), expected)
        assert params == saved
    assert len(seen) >= 330
    print(len(seen), "distinct range expressions verified")


if __name__ == "__main__":
    main()
