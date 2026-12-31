"""Differential tests using the Python syntax tree only as data."""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import parse


def reference(source, params):
    call = ast.parse(source, mode="eval").body
    generator = call.args[0]
    names = {part.id for part in ast.walk(call) if isinstance(part, ast.Name)}
    assert names - {"sum", "range", "x"} == set(params)
    assert generator.generators[0].iter.args[0].id == "n"
    operators = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    tests = {ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=",
             ast.Gt: ">", ast.GtE: ">="}

    def read(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return "x" if node.id == "x" else params[node.id]
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        if isinstance(node, ast.BinOp):
            return (operators[type(node.op)], read(node.left), read(node.right))
        assert isinstance(node, ast.IfExp)
        condition = node.test
        assert len(condition.ops) == 1 and condition.comparators[0].value == 0
        quadratic = condition.left.left.left
        linear = condition.left.left.right
        constant = condition.left.right
        return ("if", tests[type(condition.ops[0])],
                params[quadratic.left.left.id], params[linear.left.id], params[constant.id],
                read(node.body), read(node.orelse))

    return params["n"], read(generator.elt)


def exact(got, wanted):
    assert type(got) is type(wanted)
    if type(wanted) is tuple:
        assert len(got) == len(wanted)
        for item, other in zip(got, wanted):
            exact(item, other)
    else:
        assert got == wanted


def verify(source, params):
    assert source.isascii() and len(source) <= 1024
    old = params.copy()
    wanted = reference(source, params)
    got = parse(source, params)
    assert params == old
    exact(got, wanted)
    return got


def expressions():
    # These fixtures are only text for the two readers. They are never run.
    bodies = (
        "7 if {p} else -12",
        "x*2+rate if {p} else fee*x-4",
        "((x+fee)*(x--3)) if {p} else (x*x*x)",
        "(-4*x if {p} else -1)*(3*x+2) - -6",
        "rate if {p} else fee if {q} else x",
        "(rate if {p} else fee) if {q} else x",
        "((x if {p} else -1)+x*(fee if {q} else x*3))*x",
        "((x if {p} else x*x) if {q} else (x+4 if {p} else rate))",
        "0*(rate if {p} else rate)+(0*x if {q} else 1)",
        "x*x*x*x*(x*x*x*x if {p} else x*fee)",
        "(-7)*(-8)*x-(-3--12) if {p} else ((x))",
        "(2)if({p})else(-5)",
        "fee-(rate-x)-(x-rate-fee) if {p} else - 1000000",
        "gift_0+ifValue*for_rate if {p} else x2-elsewhere0",
        "x*(x*(x*(x*(x*(x*(x*(x if {p} else fee)))))))",
        "(x+(rate if {p} else fee))*(x-(-0))",
    )
    guards = (
        "{a}*x*x+{b}*x+{c}{op}0",
        "{a} * x * x + {b} * x + {c} {op} 0",
        "({a}*x*x + {b}*x + {c}){op}(0)",
        "((({a}*x)*x)+(({b})*x)+({c}){op}0)",
        "({a} * x*x  +  {b}* x + {c}  {op} 0)",
    )
    relations = ("<", "<=", "==", "!=", ">=", ">")
    for j, op in enumerate(relations):
        for i, template in enumerate(guards):
            p = template.format(a="a", b="b", c="c", op=op)
            q = guards[-1-i].format(a="A2", b="B_2", c="C2", op=relations[5-j])
            for body in bodies:
                text = body.format(p=p, q=q)
                if (i + j) % 2:
                    yield "sum (  " + text + "   for x in range ( n ) )"
                else:
                    yield "sum(" + text + " for x in range(n))"


def boundaries():
    # The arms have 23 and 25 leaves. Including the conditional yields
    # 95 nodes and the left-associated sum brings the depth to 24.
    yes = "x" + "+1" * 22
    no = "(x" + "-2" * 11 + ")*(x" + "+3" * 12 + ")"
    params = dict(a=10**30, b=-1, c=3, n=10**15)
    verify("sum(" + yes + " if a*x*x+b*x+c<0 else " + no + " for x in range(n))", params)
    chain = "0 if a*x*x+b*x+c>=0 else " * 23 + "x"
    verify("sum(" + chain + " for x in range(n))", params)

    # Fill the parameter and source length limits without adding dead fields.
    terms = []
    params = {"n": 13}
    for i in range(16):
        leaf = "x"
        if i < 15:
            leaf = f"price{i}"
            params[leaf] = 100 - i
        params[f"a{i}"] = 1 + i
        params[f"b{i}"] = -i
        params[f"c{i}"] = 10**30 - i
        terms.append(f"({leaf} if a{i}*x*x+b{i}*x+c{i}!=0 else 0)")
    source = "sum(" + "+".join(terms) + " for x in range(n))"
    source = source.replace("(", "(" + " " * (1024 - len(source)), 1)
    assert len(params) == 64 and len(source) == 1024
    verify(source, params)


def main():
    limit = 10**30
    constants = dict(a=limit, b=-limit, c=limit-1, A2=-7, B_2=0, C2=limit,
                     rate=10**6, fee=-10**6, gift_0=0, ifValue=-8,
                     for_rate=37, x2=9, elsewhere0=-15)
    examples = set()
    for source in expressions():
        examples.add(source)
        names = {p.id for p in ast.walk(ast.parse(source, mode="eval"))
                 if isinstance(p, ast.Name)} - {"x", "n", "range", "sum"}
        positive = {name: constants[name] for name in sorted(names)}
        positive["n"] = 10**15
        first = verify(source, positive)
        negative = {name: -constants[name] for name in sorted(names)}
        negative["n"] = 0
        verify(source, negative)
        exact(first, reference(source, positive))
    assert len(examples) == 480

    deep = "(" * 140 + "x - -2 if a*x*x+b*x+c>=0 else x+3" + ")" * 140
    verify("sum(" + deep + " for x in range(n))", dict(a=1, b=0, c=-2, n=7))
    shared = "sum(a*x-b if a*x*x+b*x+c!=0 else c for x in range(n))"
    verify(shared, dict(a=0, b=1, c=-1, n=16))
    verify(shared, dict(a=-6, b=-10, c=1, n=11))
    boundaries()


if __name__ == "__main__":
    main()
