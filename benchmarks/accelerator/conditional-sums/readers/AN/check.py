"""Compare with Python syntax trees used only as nonexecuting data."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from reader import parse


def reference(node, params):
    if isinstance(node, ast.Name):
        return "x" if node.id == "x" else params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub)
        assert isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.BinOp):
        token = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
        return token, reference(node.left, params), reference(node.right, params)

    assert isinstance(node, ast.IfExp)
    test = node.test
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    assert test.comparators[0].value == 0
    symbols = {
        ast.Lt: "<", ast.LtE: "<=", ast.Eq: "==",
        ast.NotEq: "!=", ast.GtE: ">=", ast.Gt: ">",
    }
    op = symbols[type(test.ops[0])]
    # Read coefficient positions from the comparison's expression tree.
    quadratic = test.left.left.left
    linear = test.left.left.right
    assert quadratic.right.id == quadratic.left.right.id == linear.right.id == "x"
    a, b, c = quadratic.left.left.id, linear.left.id, test.left.right.id
    assert len({a, b, c}) == 3
    return (
        "if", op, params[a], params[b], params[c],
        reference(node.body, params), reference(node.orelse, params),
    )


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for value, wanted in zip(actual, expected):
            same(value, wanted)
    else:
        assert actual == expected


def check(source, params):
    assert source.isascii() and len(source) <= 1024
    root = ast.parse(source).body[0].value.args[0]
    assert isinstance(root, ast.GeneratorExp)
    assert root.generators[0].iter.args[0].id == "n"
    used = {v.id for v in ast.walk(root.elt) if isinstance(v, ast.Name)}
    assert params.keys() == (used - {"x"}) | {"n"}
    expected = params["n"], reference(root.elt, params)
    before = params.copy()
    answer = parse(source, params)
    same(answer, expected)
    assert params == before
    return answer


def condition(a, b, c, op, style):
    return (
        f"{a}*x*x+{b}*x+{c}{op}0",
        f"{a} * x * x + {b} * x + {c}  {op}  0",
        f"(({a}*x*x + {b}*x + {c}){op}(0))",
        f"( (({a}) * x) * x + ({b} * x) + (({c})) {op} 0 )",
    )[style]


def combinations():
    operators = ("<", "<=", "==", "!=", ">=", ">")
    count = 0
    for index, op in enumerate(operators):
        for style in range(4):
            p = condition("bend", "slope_2", "capelse", op, style)
            q = condition("costA", "costB", "costC", operators[-index - 1], 3 - style)
            forms = (
                f"-1000000 if {p} else 1000000",
                f"x--7*x+x_2 if {p} else -0",
                f"rate- - 4*x-9 if {p} else - 15",
                f"(-3)if({p})else(4*-7)",
                f"(x if {p} else ifRate)*(x_2 if {q} else x)",
                f"rate-4-3+2*5*7 if {p} else x-(1-2)",
                f"((rate if {p} else x) if {q} else -3)",
                f"x if {p} else x-2 if {q} else elseCost",
                f"(((x+-4)))*((2 if {p} else 7)+3)",
                f"x*x*x*x*(x*x*x*x) if {p} else 0*x+rate",
                f"1-(2 if {p} else (x if {q} else -4))*-3",
                f"(x if {p} else 0)+(2 if {p} else x)",
                f"for_rate+(x-3 if {p} else x*rate)- -1000000",
                f"((x)) if {p} else ((x_2))",
            )
            for case, formula in enumerate(forms):
                source = (
                    f"sum({formula} for x in range(n))",
                    f"sum (  {formula}   for  x  in  range ( n ) )",
                    f"sum(({formula})for x in range(n))",
                    f"sum( ( {formula} )   for x in range( n ))",
                )[style]
                expr = ast.parse(source).body[0].value.args[0].elt
                for sign in (-1, 1):
                    values = {
                        "bend": sign * 10**30, "slope_2": -sign * 10**30,
                        "capelse": sign * (10**30 - 1), "costA": 0,
                        "costB": 19 * sign, "costC": -sign * 10**30,
                        "x_2": -sign * 1_000_000, "ifRate": sign,
                        "rate": sign * 1_000_000, "elseCost": 0, "for_rate": -sign,
                    }
                    params = {"n": (0, 1, 123, 10**15)[(case + style) % 4]}
                    for name in ast.walk(expr):
                        if isinstance(name, ast.Name) and name.id != "x":
                            params[name.id] = values[name.id]
                    check(source, params)
                    count += 1
    return count


def limits():
    # Five choices, 42 additions and 48 leaves give 95 expression nodes.
    # There are 15 coefficients, 48 prices and the range parameter.
    params = {"n": 10**15}
    terms = []
    for i in range(48):
        params[f"fee{i}"] = i - 19
    for i in range(5):
        params.update({f"a{i}": i + 1, f"b{i}": -i, f"c{i}": 23})
        terms.append(f"(fee{2*i} if a{i}*x*x+b{i}*x+c{i}<=0 else fee{2*i+1})")
    terms.extend(f"fee{i}" for i in range(10, 48))
    while len(terms) > 1:
        terms = [
            f"({terms[i]}+{terms[i+1]})" if i+1 < len(terms) else terms[i]
            for i in range(0, len(terms), 2)
        ]
    source = f"sum({terms[0]} for x in range(n))"
    assert len(params) == 64 and len(source) <= 1024
    long_name = "fee47" + "Z" * (1024 - len(source))
    params[long_name] = params.pop("fee47")
    source = source.replace("fee47", long_name)
    assert len(source) == 1024
    check(source, params)

    # The left-associated additions have depth 23, with a choice above.
    values = {"n": 17, "a": 1, "b": 0, "c": -1}
    formula = "+".join(["x"] * 23) + " if a*x*x+b*x+c>0 else -1"
    check(f"sum({formula} for x in range(n))", values)
    # A right-nested chain also reaches depth 24 without added grouping.
    choices = "".join(f"{i} if a*x*x+b*x+c>0 else " for i in range(23))
    check(f"sum({choices}x for x in range(n))", values)


def repeated_source():
    source = "sum(x--5*fee if a*x*x+b*x+c<=0 else -7-x-8 for x in range(n))"
    params = {"n": 41, "fee": 4, "a": 2, "b": -9, "c": 10}
    first = check(source, params)
    params.update(n=0, fee=-1_000_000, a=-10**30, b=10**30, c=0)
    second = check(source, params)
    assert first != second
    # The first tree preserves multiplication, signed leaves and left
    # association even after the caller reuses its parameter dictionary.
    expected = (
        "if", "<=", 2, -9, 10,
        ("-", "x", ("*", -5, 4)),
        ("-", ("-", -7, "x"), 8),
    )
    same(first, (41, expected))


if __name__ == "__main__":
    count = combinations()
    limits()
    repeated_source()
    print("Passed", count, "syntax comparisons, size limits and repeated reads")
