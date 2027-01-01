"""Compare immutable trees and bound rows against an independent AST walk."""

import ast
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reader import read


def expression(node, names):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        assert isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
        return -node.operand.value
    if isinstance(node, ast.Name):
        return names[node.id]
    assert isinstance(node, ast.BinOp)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}[type(node.op)]
    return op, expression(node.left, names), expression(node.right, names)


def stop_value(node, environment):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return environment[node.id]
    assert isinstance(node, ast.BinOp)
    left = stop_value(node.left, environment)
    right = stop_value(node.right, environment)
    if isinstance(node.op, ast.Add):
        return left + right
    assert isinstance(node.op, ast.Mult)
    return left * right


def reference(source, params):
    call = ast.parse(source.strip()).body[0].value
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    generator, = call.args
    rows = []
    names = params.copy()
    zero = params.copy()
    indices = []
    for clause in generator.generators:
        assert clause.iter.func.id == "range"
        stop, = clause.iter.args
        bias = stop_value(stop, zero)
        # Numeric probes recover the constant and each linear coefficient.
        row = [bias]
        for index in indices:
            point = zero.copy()
            point[index] = 1
            row.append(stop_value(stop, point) - bias)
        rows.append(tuple(row))
        key = clause.target.id
        names[key] = ("var", len(indices))
        indices.append(key)
        zero[key] = 0
    return tuple(rows), expression(generator.elt, names)


def same_types(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            same_types(a, b) for a, b in zip(actual, expected)
        )
    return True


def spaces(text, mode):
    tokens = text.split()
    if mode < 3:
        return (" " * mode).join(tokens)
    return "".join(" " * ((i + mode) % 4) + word for i, word in enumerate(tokens))


def examples():
    names = ("formal", "formal1", "sum_in", "range_for", "insum")
    available = {"formal_1": -1_000_000, "rate": 17, "rate0": 0,
                 "n": 10**15 - 100, "gap": 3}
    patterns = (
        "{0}",
        "rate0",
        "-1000000",
        "( ( {1} ) )",
        "{0} - {1} + {2} - {3} - {4}",
        "{1} - ( {0} - ( formal_1 - 1 ) )",
        "{0} * {1} * {2} * {3} * {4}",
        "{0} * ( {1} * ( {2} * ( {3} * {4} ) ) )",
        "( {0} + {1} ) * ( -7 - {2} ) + rate",
        "{0} * -2 - -1 * ( {1} + formal_1 )",
        "0 * ( {0} + {1} ) - ( rate0 - 0 )",
        "( ( {0} - {1} ) * ( rate + {2} ) + {3} ) * ( {4} - -6 )",
        "( {4} + 0 ) * -1 * ( rate0 - -11 ) + ( {0} - {0} )",
        "-2 - -3 * ( ( formal_1 ) ) - ( 0 - {0} ) * {1}",
        "rate * ( ( {0} ) - {1} ) * ( {2} - {3} ) + 1000000",
    )
    for size in range(1, 6):
        variables = tuple(names[i % size] for i in range(5))
        for mode in range(6):
            stops = []
            for i in range(size):
                if i == 0:
                    options = ("n", "0", "1000000000000000", "n + gap + 17",
                               "6 + 2 + gap", "1")
                elif i == 1:
                    options = ("formal", "1 + formal + 2", "8 * formal",
                               "gap + 5 * formal + 3 * formal", "0", "n")
                else:
                    a, b = names[0], names[i - 1]
                    options = (
                        f"{a} + {b}",
                        f"8 * {a} + n + {b}",
                        f"3 * {b} + 4 * {a} + 5 * {b} + 4 * {a} + 9",
                        f"gap + {b} + 2 + {a} + {names[i - 2]}",
                        " + ".join(names[:i]) + " + 2",
                        "0",
                    )
                stops.append(options[mode])
            pad = " " * (mode % 3)
            sep = " " * (mode + 1)
            suffix = "".join(
                f"{sep}for {name} in{sep}range{pad}({pad}{spaces(stop, mode)}{pad})"
                for name, stop in zip(names, stops)
            )
            for pattern in patterns:
                body = pattern.format(*variables)
                keys = (body + " " + " ".join(stops)).split()
                params = {key: available[key] for key in keys if key in available}
                middle = spaces(body, mode)
                if mode == 5:
                    middle = "((" + middle + "))"
                yield f"{pad}sum{pad}({pad}{middle}{suffix}{pad}){pad}", params

    # Exact size, depth and token-boundary cases.
    full = "i"
    for _ in range(5):
        full = "(" + full + "+" + full + ")"
    yield ("sum(" + full + " for i in range(0))").ljust(800), {}
    yield "sum(i" + "-0" * 23 + " for i in range(7))", {}
    yield "sum   ( i--2   for    i     in    range ( 2 ) ) ", {}
    yield "sum((0)*(-0)-p for q in range(p))", {"p": 0}
    yield ("sum((i-j+1)*c for i in range(n) for j in range(i + 1))",
           {"n": 10**12, "c": -3})


def main():
    count = 0
    for source, params in examples():
        assert source.isascii() and len(source) <= 800
        before = params.copy()
        expected = reference(source, params)
        actual = read(source, params)
        assert params == before
        assert actual == expected and same_types(actual, expected), (source, actual, expected)
        count += 1
    assert count >= 330
    print("Compared", count, "sources, including exact tree shapes and types.")


if __name__ == "__main__":
    main()
