"""Compare the iterative reader with an independent syntax-tree traversal."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    module = ast.parse(source.strip())
    assert len(module.body) == 1
    call = module.body[0].value
    assert call.func.id == "sum" and len(call.args) == 1 and not call.keywords
    gen = call.args[0]
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    indices = []
    used = set()
    bounds = []

    def scalar(node):
        if isinstance(node, ast.Constant):
            assert type(node.value) is int and node.value >= 0
            return node.value
        assert isinstance(node, ast.Name)
        used.add(node.id)
        return params[node.id]

    def collect(node):
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                collect(node.left)
                collect(node.right)
            else:
                assert isinstance(node.op, ast.Mult)
                assert isinstance(node.left, ast.Constant) and node.left.value > 0
                row[1 + indices.index(node.right.id)] += node.left.value
        elif isinstance(node, ast.Name) and node.id in indices:
            row[1 + indices.index(node.id)] += 1
        else:
            row[0] += scalar(node)

    for loop in gen.generators:
        assert not loop.ifs and not loop.is_async and loop.iter.func.id == "range"
        assert len(loop.iter.args) == 1 and not loop.iter.keywords
        assert loop.target.id not in params and loop.target.id not in indices
        row = [0] * (1 + len(indices))
        collect(loop.iter.args[0])
        assert 0 <= row[0] <= 10**15 and all(0 <= a <= 8 for a in row[1:])
        bounds.append(tuple(row))
        indices.append(loop.target.id)

    def expression(node, depth=1):
        assert depth <= 24
        if isinstance(node, ast.BinOp):
            op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
            a, da = expression(node.left, depth + 1)
            b, db = expression(node.right, depth + 1)
            return (op, a, b), da + db if op == "*" else max(da, db)
        if isinstance(node, ast.Name) and node.id in indices:
            return ("var", indices.index(node.id)), 1
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
            value = -scalar(node.operand)
        else:
            value = scalar(node)
        assert abs(value) <= 1000000
        return value, 0

    tree, degree = expression(gen.elt)
    assert degree + len(indices) <= 10
    assert len(list(ast.walk(gen.elt))) <= 63
    assert used == set(params)
    return tuple(bounds), tree


def identical(left, right):
    assert type(left) is type(right)
    if type(right) is tuple:
        assert len(left) == len(right)
        for a, b in zip(left, right):
            identical(a, b)
    else:
        assert type(right) in (int, str) and left == right


def verify(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    saved = params.copy()
    expected = reference(source, params)
    actual = read(source, params)
    identical(actual, expected)
    assert params == saved
    return actual


def variations():
    names = ("before", "index_2", "inrange", "summary3", "range_for_in")
    templates = (
        "{a}",
        "(({b}))",
        "-1000000",
        "0 * {a} + 0",
        "{a}-{b}-{c}-1",
        "{a}-({b}-({c}-1))",
        "{b}*-7*{a}+-3",
        "(-8 - -7) * ({a} + {b} * ({c} - {a}))",
        "{a} + {b} * {c} - {b} * {a}",
        "({a}*({b} + 1))*({c}-({b}+2))",
        "summer * {a} - ({b} - summer)",
        "({b} - -1000000) * summer + {c}",
        "summer",
        "(({a} * (summer - 2)) + (({c} * {b})))",
        "{a}--2*-3*({b}--5)",
        "0 - 0 + 1 * 1 * ({a} - {a})",
    )
    for size in range(1, 6):
        for case in range(80):
            params = {}
            gap = " " * (case % 4 + 1)
            pad = " " * ((case // 4) % 3)
            body = templates[case % len(templates)].format(
                a=names[0], b=names[size-1], c=names[size//2])
            if "summer" in body:
                params["summer"] = (-1000000, -17, 0, 11, 1000000)[case // 16]
            text = pad + "sum" + pad + "(" + gap + body
            for j, name in enumerate(names[:size]):
                if j == 0:
                    stop = str(case)
                    if case % 3 == 0:
                        params["forLimit"] = 10**15 - 100
                        stop += pad + "+" + pad + "forLimit"
                else:
                    x, y = names[j-1], names[0]
                    choices = (x, "8*" + x, "2 + " + x + "+ 3",
                               f"3 * {x} + {y} + 4*{x} + 0",
                               f"sumCap + {x} + 2 * {y} + 7",
                               f"{y}+{x}+{y}+1", "sumCap", "0")
                    stop = choices[(case + j) % len(choices)]
                    if "sumCap" in stop:
                        params["sumCap"] = 19
                text += (gap + "for" + gap + name + gap + "in" + gap
                         + "range" + pad + "(" + pad + stop + pad + ")")
            yield text + pad + ")" + gap, params


def check():
    seen = set()
    for source, params in variations():
        verify(source, params)
        seen.add(source)
    assert len(seen) == 400
    verify("sum((i-j+1)*c for i in range(n) for j in range(i + 1))",
           {"n": 10**12, "c": -3})
    verify("sum(-0 for init in range(1000000000000000))", {})
    verify("sum((s + 1) * ((s + 1) * (s + 1)) for s in range(suffix))",
           {"suffix": 0})
    verify("sum(1+2-3+4-5+6-7+8-9+10-11+12-13+14-15+16-17+18-19+20-i for i in range(7))", {})
    verify("sum(0+((0*-1)+-1)*(0-0) for for1 in range(0))".ljust(800), {})
    verify("sum( (((((((((((((((((z))))))))))))))))) for z in range(x + 17 + y) )",
           {"x": 10**15 - 20, "y": 3})
    verify("sum(a*b*c*(d*e) for a in range(m) for b in range(a) for c in range(n+b)"
           " for d in range(n+2*c+3*b+m) for e in range(1*a+d+0+n))", {"m": 7, "n": 20})
    full = ("sum( A+B*D-(E-C) for A in range(0) for B in range(1) for C in range(B+A)"
            " for D in range(A+3*C+2*B) for E in range(7*D+8*C+5*A+7*B+2+3*A+D+B))")
    answer = verify(full, {})
    assert answer[0][-1] == (2, 8, 8, 8, 8)
    # A new substitution must not change an earlier reply.
    sample = "sum( ((factor)) * i for i in range(cap) )"
    saved = verify(sample, {"factor": -31, "cap": 4})
    verify(sample, {"factor": 0, "cap": 13})
    assert saved == (((4,),), ("*", -31, ("var", 0)))


if __name__ == "__main__":
    check()
