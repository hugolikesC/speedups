"""Verify the fixture data without running any supplied expression."""

import ast
import keyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


REPAIRS = {
    "elsespelling": ("bracket", "esle", "else"),
    "missingrate": ("bracket", "raet", "rate"),
    "extrafactor": ("bracket", "a*x*x*x", "a*x*x"),
    "assignment": ("premium", "r = 0", "r == 0"),
    "power": ("premium", "x**2", "x*x"),
    "wrongstop": ("premium", "range(n+1)", "range(n)"),
    "leadingzero": ("premium", "05", "5"),
}
SYNTAX_ERRORS = {"elsespelling", "assignment", "leadingzero"}


def check_schema(records, count, width, seen):
    assert type(records) is tuple and len(records) == count
    for record in records:
        assert type(record) is tuple and len(record) == width
        label, source, params = record[:3]
        assert type(label) is str and label.isascii() and label.islower()
        assert label.isidentifier() and not keyword.iskeyword(label)
        assert label not in seen
        seen.add(label)
        assert type(source) is str and source.isascii() and 0 < len(source) <= 1024
        assert source.splitlines() == [source]
        assert type(params) is dict and 1 <= len(params) <= 64
        assert type(params["n"]) is int and 0 <= params["n"] <= 100
        for name, value in params.items():
            assert type(name) is str and name.isascii() and name.isidentifier()
            if label == "textfee" and name == "fee":
                assert type(value) is str and value == "15"
            else:
                assert type(value) is int and abs(value) <= 1_000_000
        if width == 4:
            assert type(record[3]) is int
        try:
            tree = ast.parse(source)
        except SyntaxError:
            assert label in SYNTAX_ERRORS
        else:
            assert label not in SYNTAX_ERRORS
            names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
            expected = set(params) | {"sum", "range", "x"}
            if label == "missingrate":
                expected.add("raet")
            assert names == expected


def check_totals(corrected):
    source, params, answer = corrected["bracket"]
    assert source == "sum((rate*x if a*x*x + b*x + c <= 0 else rate + fee) for x in range(n))"
    assert params == dict(n=8, a=1, b=-7, c=10, rate=3, fee=15)
    total = 0
    for x in range(params["n"]):
        if (x - 2) * (x - 5) <= 0:
            total += params["rate"] * x
        else:
            total += params["rate"] + params["fee"]
    assert answer == total == 3 * (2 + 3 + 4 + 5) + 4 * 18

    source, params, answer = corrected["premium"]
    assert source == "sum((x*x + 5 if p*x*x + q*x + r == 0 else base) for x in range(n))"
    assert params == dict(n=7, p=1, q=-6, r=8, base=3)
    total = 0
    for x in range(params["n"]):
        total += x * x + 5 if (x - 2) * (x - 4) == 0 else params["base"]
    assert answer == total == 9 + 21 + 5 * 3


def main():
    invalid, valid = cases(), positive()
    seen = set()
    check_schema(invalid, 8, 3, seen)
    check_schema(valid, 2, 4, seen)
    corrected = {label: rest for label, *rest in valid}
    check_totals(corrected)
    assert {label for label, _, _ in invalid} == set(REPAIRS) | {"textfee"}
    for label, source, params in invalid:
        if label == "textfee":
            original, good_params, _ = corrected["bracket"]
            assert source == original and params == dict(good_params, fee="15")
        else:
            target, typo, fix = REPAIRS[label]
            original, good_params, _ = corrected[target]
            left, match, right = source.partition(typo)
            assert match and typo not in right
            assert left + fix + right == original and params == good_params


if __name__ == "__main__":
    main()
