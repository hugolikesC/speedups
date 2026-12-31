"""Inspect syntax as data and check both tariffs with independent arithmetic."""

import ast
import builtins
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases, positive


def schema(row, width):
    assert type(row) is tuple and len(row) == width
    label, source, params = row[:3]
    assert type(label) is str and label.isascii() and label.isidentifier()
    assert label.islower() and not keyword.iskeyword(label)
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source] and source.startswith("sum(")
    assert source.endswith(" for x in range(n))")
    assert type(params) is dict and len(params) <= 64
    assert type(params["n"]) is int and 0 <= params["n"] <= 100
    tree = ast.parse(source)
    assert len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr)
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    assert names == set(params) | {"x", "sum", "range"}
    for name in params:
        assert type(name) is str and name.isascii() and name.isidentifier()
        assert name[0].isalpha() and name != "x" and name not in vars(builtins)
        assert not keyword.iskeyword(name)


def verify_controls(booth, delivery):
    # Pin the arithmetic used in the independent checks to the two
    # supplied expression trees, ignoring redundant parentheses.
    formulas = {
        "booth": "base + 2*x if a*x*x+b*x+c <= 0 else reserve",
        "delivery": "extra if p*x*x+q*x+r < 0 else (fee if a*x*x+b*x+c == 0 else rate) * (x+1)",
    }
    for label, source, params, expected in (booth, delivery):
        body = ast.parse(source).body[0].value.args[0].elt
        assert ast.dump(body) == ast.dump(ast.parse(formulas[label]).body[0].value)
        assert type(expected) is int and all(type(v) is int for v in params.values())
        assert all(abs(v) <= 10**6 for v in params.values())

    label, _, p, expected = booth
    assert label == "booth" and p["n"] == 9
    total = 0
    for x in range(p["n"]):
        heat = p["a"] * x * x + p["b"] * x + p["c"]
        assert heat == x * (x - 8)
        total += p["base"] + 2 * x if heat <= 0 else p["reserve"]
    # Nine prices in arithmetic progression from 7 to 23.
    assert expected == total == 9 * (7 + 23) // 2

    label, _, p, expected = delivery
    assert label == "delivery" and p["n"] == 8
    total = 0
    for x in range(p["n"]):
        exception = p["p"] * x * x + p["q"] * x + p["r"]
        edge = p["a"] * x * x + p["b"] * x + p["c"]
        assert edge == x * (x - 7) and exception == edge + 13
        price = p["fee"] if edge == 0 else p["rate"]
        total += p["extra"] if exception < 0 else price * (x + 1)
    # Bill all 36 units at 5, then refund 3 for each endpoint unit.
    assert expected == total == 5 * 36 - 3 * (1 + 8)


def main():
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    for row in bad:
        schema(row, 3)
    for row in good:
        schema(row, 4)
    assert len({row[0] for row in bad + good}) == 10
    assert cases() == bad and positive() == good
    verify_controls(*good)

    # The prefix and suffix on either side of the one changed leaf must
    # match the control exactly. Neither source is ever executed.
    edits = {
        "price_attribute": (0, "base", "base.real"),
        "reserve_index": (0, "reserve", "reserve[0]"),
        "reserve_list": (0, "reserve", "[reserve]"),
        "extra_tuple": (1, "extra", "(extra,)"),
        "extra_set": (1, "extra", "{extra}"),
        "extra_dict": (1, "extra", "{0: extra}"),
    }
    arguments = {
        "reserve_argument": (0, "reserve", (3,)),
        "extra_argument": (1, "extra", [7]),
    }
    assert {row[0] for row in bad} == edits.keys() | arguments.keys()
    for label, source, params in bad:
        if label in edits:
            index, name, fragment = edits[label]
            _, valid, original, _ = good[index]
            assert source.count(fragment) == valid.count(name) == 1
            assert source.split(fragment) == valid.split(name)
            assert params == original and all(type(v) is int for v in params.values())
        else:
            index, name, wrong = arguments[label]
            _, valid, original, _ = good[index]
            assert source == valid and params == {**original, name: wrong}
            assert type(params[name]) is type(wrong) and wrong[0] == original[name]


if __name__ == "__main__":
    main()
