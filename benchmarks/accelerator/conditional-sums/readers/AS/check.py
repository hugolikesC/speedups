"""Compare against an independent, syntax-only Python AST traversal."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


COMPARISONS = {ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==", ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">"}
ARITHMETIC = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}


def oracle(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        return ARITHMETIC[type(node.op)], oracle(node.left, params), oracle(node.right, params)
    assert isinstance(node, ast.IfExp)
    test = node.test
    assert len(test.ops) == 1 and test.comparators[0].value == 0
    polynomial = test.left
    squared = polynomial.left.left
    linear = polynomial.left.right
    assert squared.left.right.id == squared.right.id == linear.right.id == "x"
    a, b, c = squared.left.left.id, linear.left.id, polynomial.right.id
    assert len({a, b, c}) == 3
    return ("if", COMPARISONS[type(test.ops[0])], params[a], params[b], params[c],
            oracle(node.body, params), oracle(node.orelse, params))


def shape(node):
    if type(node) is not tuple:
        return 1, 1, int(node == "x")
    m, h, p = shape(node[-2])
    n, k, q = shape(node[-1])
    return 1+m+n, 1+max(h, k), p+q if node[0] == "*" else max(p, q)


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def check(source, values):
    assert source.isascii() and len(source) <= 1024 and "\n" not in source
    expr = ast.parse(source.strip()).body[0].value.args[0].elt
    names = {node.id for node in ast.walk(expr) if isinstance(node, ast.Name)}
    names.discard("x")
    params = {k: v for k, v in values.items() if k == "n" or k in names}
    assert params.keys() == names | {"n"} and len(params) <= 64
    original = params.copy()
    expected = params["n"], oracle(expr, params)
    size, depth, degree = shape(expected[1])
    assert size <= 95 and depth <= 24 and degree <= 8
    actual = parse(source, params)
    assert params == original
    assert same(actual, expected), (source, actual, expected)
    return size, depth, degree


def layout(tokens, rng, compact):
    result = []
    previous = ""
    for token in tokens:
        gap = 0 if compact else rng.randrange(4)
        if previous and (previous[-1].isalnum() or previous[-1] == "_") and token[0].isalnum():
            gap += 1
        result.append(" " * gap + token)
        previous = token
    return "".join(result) + ("" if compact else "  ")


def generated():
    templates = (
        "x if {p} else -1",
        "( ( x - 1 + 2 ) if {p} else x * -3 )",
        "offset - x * 2 * -3 - fee if {p} else rate - x - 9",
        "x * ( fee if {p} else offset ) + rate * ( x if {q} else 0 )",
        "x + rate if {p} else offset - 1 if {q} else fee - 3 if {r} else -7",
        "( rate if {p} else x ) if {q} else ( x - 4 if {r} else fee )",
        "( ( -1000000 ) ) - ( x - ( 1000000 - x ) ) * ( x if {p} else -2 )",
        "x - -3 * ( ( x if {p} else 0 ) * ( -5 if {q} else x ) )",
        "( 7 - x - fee - 2 if {p} else -0 ) * x * x * x",
        "rate * ( -4 if {p} else ( 3 if {q} else -2 ) - x ) - ( ( x ) )",
        "x * x * x * x * x * x * x * x if {p} else -2 * x",
        "( ( x if {p} else fee ) + ( -1 if {q} else x ) ) if {r} else x - -1",
    )
    ops = tuple(COMPARISONS.values())
    limit = 10**30
    rng = Random(23071)
    for template in templates:
        for i, op in enumerate(ops):
            p = f"before_x * x * x + ifRate * x + elseRate {op} 0"
            q = f"rate1 * x * x + rate11 * x + rate_1 {ops[(i + 1) % 6]} 0"
            r = f"sum_ * x * x + inRange * x + for_ {ops[(i + 2) % 6]} 0"
            body = template.format(p=p, q=q, r=r)
            tokens = ("sum ( " + body + " for x in range ( n ) )").split()
            for compact in (True, False):
                for k, sign in enumerate((-1, 1, -1, 1)):
                    # Repeat compact text with new values. Vary every spaced form.
                    source = layout(tokens, rng, compact)
                    yield source, {
                        "n": (0, 1, 937, 10**15)[k],
                        "before_x": sign * limit, "ifRate": -sign * limit, "elseRate": k - 2,
                        "rate1": 0, "rate11": sign * (limit - 1), "rate_1": limit,
                        "sum_": 0, "inRange": 0, "for_": sign,
                        "offset": -sign * 1000000, "fee": k - 2, "rate": sign * 1000000,
                    }


def boundaries():
    values = {"n": 10**15, "a": -1, "b": 2, "c": 0}
    branch = "x" + "-1" * 21 + "-(2-3)"
    source = f"sum({branch} if a*x*x+b*x+c>=0 else {branch} for x in range(n))"
    assert check(source, values) == (95, 24, 1)

    # Twenty-one nested alternatives use exactly 63 coefficient names plus n.
    params = {"n": 10**15}
    body = "x"
    for j in range(21):
        sign = 1 if j % 2 else -1
        params.update({f"a{j}": sign, f"b{j}": 0, f"c{j}": -sign * 10**30})
        body = f"{j} if a{j}*x*x+b{j}*x+c{j}<0 else " + body
    source = f"sum({body} for x in range(n))"
    assert len(source) <= 1024 and len(params) == 64
    assert check(source.ljust(1024), params) == (43, 22, 1)

    # Decimal suffixes inside identifiers must stay inside the name.
    shared = "sum((fee1if+x)if (fee1if*x*x+rate0else*x+cost2for<=0)else(rate0else-x*cost2for)for x in range(n))"
    for sign in (1, -1):
        check(shared, {"n": 91, "fee1if": 8*sign, "rate0else": 0, "cost2for": -12*sign})

    for op in COMPARISONS.values():
        check(f"sum(((x))if (a*x*x+b*x+c {op} 0) else(-17)for x in range(n))", values)
        check(f"sum(- 3 if ((a*x)*x+(b*x)+c){op}(0) else x--5 for x in range(n))", values)


if __name__ == "__main__":
    count = 0
    unique = set()
    for source, params in generated():
        check(source, params)
        unique.add(source)
        count += 1
    assert len(unique) >= 360
    boundaries()
    print(count, "generated comparisons on", len(unique), "distinct sources and 16 boundary cases passed")
