"""Compare the reader with structural parsing and numerical stop probes."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound_value(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return env[node.id]
    assert isinstance(node, ast.BinOp)
    left, right = bound_value(node.left, env), bound_value(node.right, env)
    if isinstance(node.op, ast.Add):
        return left + right
    assert isinstance(node.op, ast.Mult)
    return left * right


def tree(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return op, tree(node.left, values), tree(node.right, values)


def reference(source, params):
    call = ast.parse(source.strip()).body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    gen, = call.args
    assert isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 5
    bounds = []
    previous = []
    env = params.copy()
    values = params.copy()
    for generator in gen.generators:
        assert generator.iter.func.id == "range" and not generator.ifs
        stop, = generator.iter.args
        origin = bound_value(stop, env)
        assert 0 <= origin <= 10**15
        row = [origin]
        # Each unit input exposes one column independently of term order.
        for name in previous:
            env[name] = 1
            coefficient = bound_value(stop, env) - origin
            assert 0 <= coefficient <= 8
            row.append(coefficient)
            env[name] = 0
        name = generator.target.id
        assert name not in env
        env[name] = 0
        values[name] = ("var", len(previous))
        previous.append(name)
        bounds.append(tuple(row))
    used = {node.id for node in ast.walk(gen) if isinstance(node, ast.Name)}
    assert used - set(previous) - {"range"} == set(params)
    return tuple(bounds), tree(gen.elt, values)


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int
        return 1, 1, 1
    assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, b, c = shape(node[1])
    x, y, z = shape(node[2])
    return 1 + a + x, 1 + max(b, y), c + z if node[0] == "*" else max(c, z)


def compare(source, params):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    before = params.copy()
    expected = reference(source, params)
    result = read(source, params)
    assert params == before
    assert result == expected, (source, params, result, expected)
    assert type(result) is tuple
    bounds, expr = result
    assert type(bounds) is tuple
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
    nodes, depth, degree = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10


def fixed_examples():
    # Left and right grouping, a zero product, adjacent minus signs and
    # repeated terms with misleadingly similar identifiers.
    yield "sum(i-j*2-j+1 for i in range(8) for j in range(i+1))", {}
    yield " sum  ( ( ( -1000000 ) )   for    before   in   range  ( 0 )  )  ", {}
    yield "sum(0*-5*-3-0--7 for index in range(1000000000000000))", {}
    yield "sum(i-(j-k) for i in range(1) for j in range(i) for k in range(i+j))", {}
    yield "sum(a*a*a*a*a*a*a*a*a for a in range(n))", {"n": 10**15}
    yield "sum((i+j)*(i-j)*(-1)*w for i in range(n) for j in range(i+1))", {
        "w": -1_000_000, "n": 0,
    }
    yield (
        "sum ( (sum1+sum11) * (Sum1-col_1) - -1  for sum1 in range(rangeTop) "
        "for sum11 in range ( 7*sum1 + shift + sum1 )  for Sum1 in range(1+sum11+sum1)"
        " for col_1 in range(3*Sum1+shift+sum11+1+3*Sum1+shift+sum1) )"
    ), {"rangeTop": 10**15, "shift": 4}
    yield (
        "sum(for_in_range_sum + inSum - before for for_in_range_sum in range (within) "
        "for inSum in range(2 * for_in_range_sum+5) for before in range(inSum+3))"
    ), {"within": 11}
    yield "sum((-1)*(-1)*(0-0)*0 for x in range(1))", {}
    yield "sum(weight for i in range(0) for j in range(0))", {"weight": -100}
    yield "sum(i--2*-3--4 for i in range(0+1+pad+pad))", {"pad": 0}
    yield "sum(x + y * z - (x + y) * z for x in range(2) for y in range(x) for z in range(y + x))", {}
    yield (
        "sum(-0*(zero-(-0))+a-b*c*d*e for a in range(span+span) "
        "for b in range(8*a) for c in range(0) for d in range(a+b+c) "
        "for e in range(d+span+4*c+8*b+7*d+span+4*c+a+7*a))"
    ), {"zero": 0, "span": 500_000_000_000_000}
    # Identical text can have different parameters on successive calls.
    for value in (0, -7, 16, 0):
        yield "sum(gain - index * gain for index in range(n))", {"gain": value, "n": value + 7}
    # Maximum node count, maximum left depth, and the input length boundary.
    balanced = "1"
    for _ in range(5):
        balanced = "(" + balanced + "-" + balanced + ")"
    yield "sum(" + balanced + " for i in range(1))", {}
    yield "sum(" + "-".join(["x"] * 24) + " for x in range(1))", {}
    name = "for_in_sum_range" * 22
    yield f"sum(({name}) for {name} in range(1))".ljust(800), {}
    yield ("sum(q for q in range(" + "0+" * 380 + "7))").rjust(800), {}


def random_example(rng, width, serial):
    families = (
        ("i", "j", "k", "u", "v"),
        ("forage", "within", "rangeMax", "summed", "in_sum"),
        ("i0", "i00", "i_0", "I0", "i_00"),
        ("before", "format1", "infer", "insider", "sumRange"),
    )
    names = families[serial % len(families)][:width]
    params = {}

    def space():
        return " " * rng.randrange(3)

    def join(tokens):
        return "".join(part + space() for part in tokens)

    def formula(depth, budget):
        if depth == 0 or rng.randrange(6) == 0:
            options = ["0", "-1", "-1000000", "1000000", "gain", "bias"]
            if budget:
                options.extend(names * 3)
            term = rng.choice(options)
            if term in ("gain", "bias"):
                params[term] = rng.randint(-1_000_000, 1_000_000)
            return [term]
        left = rng.randint(0, budget)
        tokens = formula(depth - 1, left)
        tokens.append(rng.choice(("+", "-", "*")))
        tokens.extend(formula(depth - 1, budget - left))
        return ["("] + tokens + [")"] if rng.randrange(2) else tokens

    text = space() + "sum" + space() + "(" + space() + join(formula(3, 5))
    for i, name in enumerate(names):
        if not i:
            if serial % 3 == 0:
                terms = [str(rng.choice((0, 1, 10**15)))]
            else:
                params["forLimit"] = rng.randrange(10**15)
                terms = ["forLimit", "1"] if serial % 3 == 1 else ["forLimit"]
        else:
            terms = []
            for prior in names[:i]:
                factor = rng.randint(1, 8)
                if factor == 1:
                    terms.append(prior)
                elif rng.randrange(2):
                    terms.append(str(factor) + " * " + prior)
                else:
                    terms.extend((prior, str(factor - 1) + " * " + prior))
            if rng.randrange(2):
                params["pad_in"] = serial
                terms.extend(("pad_in", "2"))
            rng.shuffle(terms)
        text += " for " + space() + name + space() + " in " + space()
        text += "range" + space() + "(" + space() + join(" + ".join(terms).split()) + ")" + space()
    return text + ")" + space(), params


def main():
    count = 0
    for source, params in fixed_examples():
        compare(source, params)
        count += 1
    rng = Random(61034)
    for width in range(1, 6):
        for serial in range(80):
            compare(*random_example(rng, width, serial))
            count += 1
    print(f"Passed {count} independent syntax-tree comparisons.")


if __name__ == "__main__":
    main()
