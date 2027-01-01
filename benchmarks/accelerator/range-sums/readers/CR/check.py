"""Compare the import-free reader with a restricted Python syntax-tree oracle."""

import ast
import keyword
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def stop_value(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    assert isinstance(node, ast.BinOp)
    if isinstance(node.op, ast.Add):
        return stop_value(node.left, env) + stop_value(node.right, env)
    assert isinstance(node.op, ast.Mult) and isinstance(node.left, ast.Constant)
    assert isinstance(node.right, ast.Name) and 1 <= node.left.value <= 8
    return node.left.value * env[node.right.id]


def tree(node, names, params, depth=1):
    assert depth <= 24
    if isinstance(node, ast.Name):
        if node.id in names:
            return ("var", names.index(node.id)), 1
        assert abs(params[node.id]) <= 1_000_000
        return params[node.id], 0
    if isinstance(node, ast.Constant):
        assert type(node.value) is int and 0 <= node.value <= 1_000_000
        return node.value, 0
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value, 0
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    a, da = tree(node.left, names, params, depth + 1)
    b, db = tree(node.right, names, params, depth + 1)
    degree = da + db if op == "*" else max(da, db)
    return (op, a, b), degree


def oracle(source, supplied):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    call = ast.parse(source.strip()).body[0].value
    assert call.func.id == "sum" and len(call.args) == 1
    query = call.args[0]
    assert 1 <= len(query.generators) <= 5 and len(list(ast.walk(query.elt))) <= 63
    indices = tuple(g.target.id for g in query.generators)
    assert len(set(indices)) == len(indices) and not set(indices).intersection(supplied)
    used = {n.id for n in ast.walk(query) if isinstance(n, ast.Name)} - set(indices) - {"range"}
    params = {k: v for k, v in supplied.items() if k in used}
    assert set(params) == used
    names = []
    bounds = []
    for clause in query.generators:
        name = clause.target.id
        assert name[0].isalpha() and name.isidentifier() and not keyword.iskeyword(name)
        assert clause.iter.func.id == "range" and len(clause.iter.args) == 1
        stop = clause.iter.args[0]
        # Recover each coefficient by finite differences at zero.
        env = dict.fromkeys(names, 0)
        env.update(params)
        offset = stop_value(stop, env)
        coefficients = tuple(stop_value(stop, {**env, k: 1}) - offset for k in names)
        assert 0 <= offset <= 10**15 and all(0 <= c <= 8 for c in coefficients)
        bounds.append((offset, *coefficients))
        names.append(name)
    expr, degree = tree(query.elt, names, params)
    assert degree + len(names) <= 10
    return params, (tuple(bounds), expr)


def exact(got, want):
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(exact(x, y) for x, y in zip(got, want))
    return got == want


def check(source, supplied):
    params, want = oracle(source, supplied)
    before = params.copy()
    got = read(source, params)
    assert params == before
    assert exact(got, want), (source, params, got, want)


def boundaries():
    long_name = "A" + "b" * (799 - len("sum(1 for i in range())"))
    yield "sum(1 for i in range(" + long_name + "))", {long_name: 10**15}
    yield "sum(-0--1000000*-2 for i in range(0))", {}
    yield "sum(" + "-".join(["1"] * 21) + " for i in range(99))", {}
    yield "sum(" + "*".join(["u"] * 9) + " for u in range(1000000000000000))", {}
    yield "  sum ( ((rate))  for   n2   in    range ( n )  )  ", {"rate": -1_000_000, "n": 0}
    yield "sum(a--1*-2+-3 for a in range(42) for b in range(1*a + 4*a+a+a+a))", {}
    yield ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))",
           {"c": -3, "n": 10**12})
    yield ("sum(((i-j)*(j-(i-k)))*(-7) for i in range(n) for j in range(n)"
           " for k in range(2*i+j+5+2*j+i+n))", {"n": 10**12})
    yield ("sum((afor-ain)-(ain-afor) for afor in range(summer)"
           " for ain in range(afor) for x in range(ain+afor+afor))", {"summer": 0})
    yield ("sum(a-(b-c)-(d-e) for a in range(9) for b in range(a)"
           " for c in range(a+8*b) for d in range(2*c+5*b+a+1)"
           " for e in range(a+2*b+3*c+4*d+200))", {})
    yield "sum(((-2))*(0*gain+gain) for i in range(big+1+3))", {"big": 10**15-4, "gain": 0}
    yield ("   sum ( unit - -6 * ( idx + 1 )   for   idx    in range ( end ) "
           " for nextIdx in range ( idx + idx + 6 * idx + end ) )  ",
           {"unit": 1_000_000, "end": 10**15})
    yield ("sum(a*(b*(c*(d*e))) for a in range(n) for b in range(n) "
           "for c in range(n) for d in range(n) for e in range(n))", {"n": 0})


def precedence_cases():
    # Exercise every pair of binary operators with and without grouping.
    suffix = (" for item in range(count_in)"
              " for subitem in range(item+item+item+item+item+item+item+item+1))")
    for op in "+-*":
        for other in "+-*":
            for a, b, c in (("item", "-2", "shift"), ("-3", "subitem", "-0")):
                for body in (a + op + b + other + c,
                             "(" + a + op + b + ")" + other + c,
                             a + op + "(" + b + other + c + ")"):
                    yield "sum(" + body + suffix, {"count_in": 43, "shift": -17}


def spaced(text, rng):
    parts = [" " * rng.randrange(4)]
    for ch in text:
        if ch == " ":
            parts.append(" " * rng.randint(1, 4))
        elif ch in "+*()":
            parts.append(" " * rng.randrange(3) + ch + " " * rng.randrange(3))
        elif ch == "-":
            parts.append(" " * rng.randrange(3) + ch)
        else:
            parts.append(ch)
    return "".join(parts)


def generated():
    rng = Random(6157)
    pool = ("forage", "in2", "rangeIn", "sum1", "a", "a0", "a_0", "a00", "A", "sum_for_in")
    for d in range(1, 6):
        for test in range(96):
            names = rng.sample(pool, d)
            a, b, c = rng.choices(names, k=3)
            params = {"n": rng.randrange(10**14), "n1": rng.randrange(50),
                      "before": rng.randint(-999999, 999999), "gain": rng.randint(-20, 20)}
            expr = (
                f"{a}*({b}-({c}+gain))--7",
                f"-17*{a}*-3-before*({b}-gain)",
                f"(({a}))+{b}-{c}*({a}+before)*{b}",
                f"gain-({a}-before)-{b}*{c}",
                f"((({a})))",
                f"{a}--2*({b}--3*({c}--4))",
                "before",
                f"{a}*0+({b}-{b})-0",
                f"({a}*{b})*({c}*{a})*{b}",
                f"{a}-{b}-{c}-gain-1",
                f"-1+before*gain*({a}-({b}+{c}))",
                "-1000000",
            )[test % 12]
            source = "sum(" + expr
            for i, name in enumerate(names):
                choices = ["n", "n1", "0", "11+n1+3", "n+5+n1+n"]
                if i:
                    prev = names[i-1]
                    choices += [prev, f"{prev}+1", f"2*{prev}+n1+6*{prev}"]
                if i >= 2:
                    mixed = "+".join(f"{k+1}*{v}" for k, v in enumerate(names[:i]))
                    choices += [mixed, f"n1+{mixed}+1+{names[0]}", f"{prev}+{names[0]}+2"]
                bound = choices[-1] if test % 5 == 0 else rng.choice(choices)
                source += f" for {name} in range({bound})"
            yield spaced(source + ")", rng), params


if __name__ == "__main__":
    seen = set()
    for text, values in (*boundaries(), *precedence_cases(), *generated()):
        check(text, values)
        seen.add(text)
    assert len(seen) >= 330
    print(f"Matched {len(seen)} distinct valid expressions against the AST oracle.")
