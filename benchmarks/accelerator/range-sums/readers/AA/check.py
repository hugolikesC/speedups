"""Compare the reader with a separate interpretation of Python syntax trees."""

import ast
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def reference(source, params):
    generator = ast.parse(source.strip()).body[0].value.args[0]
    positions = {}
    bounds = []
    for clause in generator.generators:
        row = [0] * (1 + len(positions))
        pending = [clause.iter.args[0]]
        while pending:
            term = pending.pop()
            if isinstance(term, ast.Constant):
                row[0] += term.value
            elif isinstance(term, ast.Name):
                if term.id in params:
                    row[0] += params[term.id]
                else:
                    row[positions[term.id] + 1] += 1
            elif isinstance(term.op, ast.Add):
                pending.extend((term.left, term.right))
            else:
                assert isinstance(term.op, ast.Mult)
                row[positions[term.right.id] + 1] += term.left.value
        bounds.append(tuple(row))
        positions[clause.target.id] = len(positions)

    symbols = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}

    def expression(node):
        if isinstance(node, ast.Name):
            if node.id in params:
                return params[node.id]
            return ("var", positions[node.id])
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.UnaryOp):
            assert isinstance(node.op, ast.USub)
            return -node.operand.value
        return (symbols[type(node.op)], expression(node.left), expression(node.right))

    return tuple(bounds), expression(generator.elt)


def check(source, params):
    assert 0 < len(source) <= 800 and source.isascii() and source.isprintable()
    expected = reference(source, params)
    before = params.copy()
    result = read(source, params)
    assert params == before
    assert result == expected, (source, result, expected)
    pairs = [(result, expected)]
    while pairs:
        actual, wanted = pairs.pop()
        assert type(actual) is type(wanted)
        if isinstance(wanted, tuple):
            pairs.extend(zip(actual, wanted))
    return result


def sample(rng, loops, leaves):
    indices = ("forX", "in1", "sum_in", "range2", "in1_2")[:loops]
    params = {}

    def atom():
        word = rng.choice(indices + ("0", "-0", "1", "-5", "1000000", "-1000000",
                                     "before", "forX2", "sum_in_a", "range20"))
        if word in ("before", "forX2", "sum_in_a", "range20"):
            params.setdefault(word, rng.randint(-1000000, 1000000))
        return "(" + word + ")" if rng.randrange(5) == 0 else word

    def formula(size, degree):
        if size == 1:
            return atom()
        mid = size // 2
        if degree > 1 and rng.randrange(3) == 0:
            split = rng.randrange(1, degree)
            left = formula(mid, split)
            right = formula(size - mid, degree - split)
            return "(" + left + ")*(" + right + ")"
        value = formula(mid, degree) + rng.choice(("+", "-")) + formula(size - mid, degree)
        if size >= 12 or rng.randrange(3) == 0:
            return "(" + value + ")"
        return value

    text = "sum(" + formula(leaves, 10 - loops)
    for i, name in enumerate(indices):
        terms = []
        for previous in indices[:i]:
            coefficient = rng.randrange(9)
            if coefficient > 1 and rng.randrange(2):
                terms.append(previous)
                coefficient -= 1
            if coefficient:
                terms.append(previous if coefficient == 1 else str(coefficient) + "*" + previous)
        if rng.randrange(2):
            params["n"] = 10**12
            terms.append("n")
        if not terms or rng.randrange(2):
            terms.append(str(rng.randrange(10)))
        rng.shuffle(terms)
        text += " for " + name + " in range(" + "+".join(terms) + ")"
    text += ")"

    # Extra spaces never split a name, number or signed literal.
    spaced = [" " * rng.randrange(4)]
    slack = 800 - len(text) - len(spaced[0])
    assert slack >= 0
    for char in text:
        spaced.append(char)
        if char in " ()+*":
            width = min(slack, rng.randrange(4))
            spaced.append(" " * width)
            slack -= width
    return "".join(spaced), params


def main():
    example = "sum((i-j+1)*c for i in range(n) for j in range(i + 1))"
    assert check(example, {"n": 10**12, "c": -3}) == (
        ((10**12,), (1, 1)),
        ("*", ("+", ("-", ("var", 0), ("var", 1)), 1), -3),
    )
    check("sum(x for x in range(0))", {})
    check("sum(-0 for A in range(1000000000000000))", {})
    check("sum(((v)) for v in range(n))".ljust(800), {"n": 7})
    check(" sum  ( -1 - -2 - -3 * -4 * k  for   k  in   range ( 8 ) ) ", {})
    check("sum(a-(b-c)+a*(b*c) for a in range(7) for b in range(a) "
          "for c in range(3*a+4*b+a+4*a+4*b+7+offset))", {"offset": -5})
    check("sum(rangein+sumfor for forin in range(7) for rangein in range(forin))",
          {"sumfor": -1000000})
    check("sum(" + "*".join(["x"] * 9) + " for x in range(17))", {})
    check("sum(" + "-".join(["x"] * 24) + " for x in range(1))", {})
    check("sum(" + "(" * 23 + "i" + ")" * 23 + " for i in range(1))", {})
    check("sum(0*0+0-0 for i in range(1))", {})
    check("sum(z*i+z for i in range(z))", {"z": 0})
    check("sum(a+A-A*a for a in range(3) for A in range(a+1))", {})
    check("sum(k*-1--1*-2 for k in range(1+k0+1+k0))", {"k0": 400})
    check("sum(1-(2-(3-4))*5-6 for q in range(42))", {})
    check("sum(((i*i)*(i-i))*((i+1)*(i-1)) for i in range(i0))",
          {"i0": 4})
    check("sum(v for v in range(n+n+m+m+1))", {"n": 900, "m": -600})
    check("sum(suminforrange for x in range(10))", {"suminforrange": 1000000})
    check("sum(e for a in range(2) for b in range(a) for c in range(b) "
          "for d in range(c) for e in range(8*d+8*c+8*b+8*a+1000000000000000))", {})
    long_name = "forinrangeSUM" + "X" * 370
    check(f"sum({long_name} for {long_name} in range(1))".rjust(800), {})
    rng = Random(3161)
    for loops in range(1, 6):
        for leaves in range(1, 33):
            for _ in range(3):
                check(*sample(rng, loops, leaves))
    print("Passed 20 explicit and 480 generated comparisons.")


if __name__ == "__main__":
    main()
