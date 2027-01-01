"""Compare the local reader with a restricted syntax-tree reference."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def bound_value(node, values):
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    assert isinstance(node, ast.BinOp)
    a = bound_value(node.left, values)
    b = bound_value(node.right, values)
    if isinstance(node.op, ast.Mult):
        return a * b
    assert isinstance(node.op, ast.Add)
    return a + b


def tree(node, params, indices):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.Name):
        if node.id in params:
            return params[node.id]
        return ("var", indices.index(node.id))
    assert isinstance(node, ast.BinOp)
    operation = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return (operation, tree(node.left, params, indices), tree(node.right, params, indices))


def reference(source, params):
    statement, = ast.parse(source.strip()).body
    root = statement.value
    assert root.func.id == "sum"
    generator, = root.args
    rows = []
    indices = []
    for clause in generator.generators:
        assert clause.iter.func.id == "range"
        stop, = clause.iter.args
        # Recover a stop's affine columns from values at zero and each unit vector.
        values = {**params, **dict.fromkeys(indices, 0)}
        constant = bound_value(stop, values)
        row = [constant]
        for name in indices:
            values[name] = 1
            row.append(bound_value(stop, values) - constant)
            values[name] = 0
        assert 0 <= constant <= 10**15 and all(0 <= k <= 8 for k in row[1:])
        assert clause.target.id not in values
        indices.append(clause.target.id)
        rows.append(tuple(row))
    used = {n.id for n in ast.walk(generator) if isinstance(n, ast.Name)}
    assert set(params) == used - set(indices) - {"range"}
    return tuple(rows), tree(generator.elt, params, indices)


def exact_type(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        for a, b in zip(actual, expected):
            exact_type(a, b)


def check(source, params, hand=None):
    assert source.isascii() and source.isprintable() and len(source) <= 800
    expected = reference(source, params)
    if hand is not None:
        assert expected == hand
    backup = params.copy()
    actual = read(source, params)
    assert actual == expected, (source, params, actual, expected)
    exact_type(actual, expected)
    assert params == backup


def boundaries():
    a, b = ("var", 0), ("var", 1)
    check("  sum  (  a--3 - b * 2* -4   for a in range ( 0 )  "
          "for  b  in   range ( 2 * a + a + 1 * a ) ) ",
          {}, (((0,), (0, 4)), ("-", ("-", a, -3), ("*", ("*", b, 2), -4))))
    check("sum(a-b for a in range(blank) for b in range(blank + blank + 8*a) "
          "for c in range(3*b+7*a+blank+5*b+a))", {"blank": 0},
          (((0,), (0, 8), (0, 8, 8)), ("-", a, b)))
    check("sum(0*-0+a for a in range(s+0+s) for b in range(s+1*a+a+s))",
          {"s": 0}, (((0,), (0, 2)), ("+", ("*", 0, 0), a)))
    check("sum((a-(b-(-3)))*0 for a in range(n) for b in range(a+1))",
          {"n": 10**15}, (((10**15,), (1, 1)), ("*", ("-", a, ("-", b, -3)), 0)))
    check("sum(0*0-0-0 for a in range(0))", {},
          (((0,),), ("-", ("-", ("*", 0, 0), 0), 0)))
    check("sum(  ((-1000000)) for a in range(1000000000000000))", {})
    check("sum((((0))) for a in range(n))", {"n": 0})
    check("sum((a+0)*(b-0)*(a+b) for a in range(1) for b in range(8*a))", {})
    check("sum(p-i-2*3*(i-1)*-3 for i in range(n))", {"p": -1000000, "n": 1})
    check("sum(inrange - a_inrange + forin*sum2 for inrange in range(n) "
          "for a_inrange in range(inrange) for forin in range(3*inrange+5*inrange"
          "+2*a_inrange+k+3+k) for sum2 in range(1+forin+a_inrange+inrange))",
          {"n": 5, "k": 31})
    check("sum(i*j*k*ell*m for i in range(2) for j in range(i) "
          "for k in range(j+i+1) for ell in range(2*j+k+i) "
          "for m in range(i+2*j+3*k+4*ell+1))", {})
    check("sum(-2*-3*-4+-5--6 for line in range(limit))", {"limit": 10**15})
    check("sum(" + "-".join(["x"] * 24) + " for x in range(7))", {})
    full = "x"
    for _ in range(5):
        full = "(" + full + "+" + full + ")"
    check("sum(" + full + " for x in range(1))", {})
    long_name = "for_inrange2sum" * 20
    check(("sum(" + long_name + " for " + long_name + " in range(1))").ljust(800), {})
    for val in (-1000000, 0, 1000000):
        check("sum(((fee)) for x in range(4))", {"fee": val}, (((4,),), val))


def example(rng, trial):
    d = trial % 5 + 1
    names = ("i", "i2", "before", "inrange", "sum_3")[:d]
    params = {"sumfee": rng.choice((-1000000, -8, 0, 9, 1000000))}

    def space():
        return " " * rng.randrange(3)

    def gap():
        return " " * rng.randint(1, 3)

    def join(left, op, right):
        return left + space() + op + space() + right

    def body(words):
        if len(words) == 1:
            result = words[0]
        else:
            split = rng.randrange(1, len(words))
            result = join(body(words[:split]), rng.choice("+-*"), body(words[split:]))
        if rng.randrange(3) == 0:
            result = "(" + space() + result + space() + ")"
        return result

    # At most five leaves can be index names, even in an all-product tree.
    words = ["sumfee"]
    for _ in range(rng.randrange(6)):
        words.append(rng.choice(names + ("-1", "-77", "0", "456", "sumfee")))
    rng.shuffle(words)
    source = space() + "sum" + space() + "(" + space() + body(words)
    for i, name in enumerate(names):
        if i == 0:
            if trial % 3:
                terms = ["length"]
                params["length"] = rng.choice((0, 8, 10**15))
            else:
                terms = [str(rng.randint(0, 100))]
        elif rng.randrange(4) == 0:
            terms = [rng.choice(names[:i])]
        else:
            terms = [str(rng.randrange(13)), "offset"]
            params["offset"] = 7
            for prior in names[:i]:
                weight = rng.randint(1, 8)
                if weight > 1 and rng.randrange(2):
                    terms.append(prior)
                    weight -= 1
                terms.append(prior if weight == 1 else join(str(weight), "*", prior))
        rng.shuffle(terms)
        stop = (space() + "+" + space()).join(terms)
        source += (gap() + "for" + gap() + name + gap() + "in" + gap()
                   + "range" + space() + "(" + space() + stop + space() + ")")
    return source + space() + ")" + space(), params


if __name__ == "__main__":
    boundaries()
    random = Random(6105)
    for trial in range(600):
        check(*example(random, trial))
    print("600 generated cases and all boundary cases passed")
