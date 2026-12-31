"""Audit the fixed pricing syntax as data and check each single-key repair."""

import ast
import builtins
import keyword
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


# These three reviewed templates fix the allowed operations and polynomial
# shapes. Parameter names are collected from the syntax, even in dead terms.
TARIFF = ("sum((base_fee + x if curve*x*x + tilt*x + level <= 0 else flat_fee) "
          "for x in range(n))")
DISPATCH = ("sum((rush_rate*x if rise*x*x + slope*x + shift < 0 else "
            "(inspect_fee if peak*x*x + drift*x + notch == 0 else basic_fee)) "
            "for x in range(n))")
WAIVED = ("sum(0*reserve + (base_fee + x if curve*x*x + tilt*x + level <= 0 "
          "else flat_fee) for x in range(n))")


def problems(source, params):
    assert type(source) is str and source in (TARIFF, DISPATCH, WAIVED)
    assert source.isascii() and len(source) <= 1024 and len(source.splitlines()) == 1
    assert type(params) is dict and len(params) <= 64
    tree = ast.parse(source)
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    names -= {"x", "sum", "range"}
    coefficients = set()
    leaders = []
    for test in (node for node in ast.walk(tree) if isinstance(node, ast.Compare)):
        terms = [node for node in ast.walk(test.left)
                 if isinstance(node, ast.Name) and node.id != "x"]
        assert len(terms) == len({term.id for term in terms}) == 3
        coefficients.update(term.id for term in terms)
        leaders.append(min(terms, key=lambda term: term.col_offset).id)
    assert any(params.get(name) for name in leaders)
    for name in (names | params.keys()) - {"n"}:
        assert type(name) is str and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", name)
        assert name != "x" and not keyword.iskeyword(name) and not hasattr(builtins, name)
    issues = {("missing", k) for k in names - params.keys()}
    issues.update(("extra", k) for k in params.keys() - names)
    for name, value in params.items():
        assert type(value) in (int, float)
        if type(value) is not int:
            issues.add(("type", name))
        elif name == "n":
            assert 0 <= value <= 10**15
        elif abs(value) > (10**30 if name in coefficients else 10**6):
            issues.add(("bound", name))
    return issues


def totals(source, p):
    n = p["n"]
    assert 0 <= n <= 100
    if source in (TARIFF, WAIVED):
        assert (p["curve"], p["tilt"], p["level"]) == (1, -8, 12)
        total = 0
        for i in range(n):
            if (i - 2) * (i - 6) <= 0:
                total += p["base_fee"] + i
            else:
                total += p["flat_fee"]
        return total
    assert source == DISPATCH
    assert (p["rise"], p["slope"], p["shift"]) == (1, -8, 7)
    assert (p["peak"], p["drift"], p["notch"]) == (1, -16, 64)
    total = 0
    for i in range(n):
        if (i - 1) * (i - 7) < 0:
            total += i * p["rush_rate"]
        elif i == 8:
            total += p["inspect_fee"]
        else:
            total += p["basic_fee"]
    return total


def main():
    corrections = {
        "nostop": ("missing", "n", 10, 150),
        "notchgap": ("missing", "notch", 64, 126),
        "hiddenfee": ("missing", "inspect_fee", 13, 113),
        "zeroterm": ("missing", "reserve", 5, 150),
        "extrabase": ("extra", "base", None, 150),
        "emptyextra": ("extra", "storage", None, 0),
        "halfrate": ("type", "rush_rate", 4, 126),
        "overlimit": ("bound", "tilt", -8, 150),
    }
    bad, good = cases(), positive()
    assert type(bad) is type(good) is tuple and len(bad) == 8 and len(good) == 2
    assert bad == cases() and good == positive()
    labels = set()
    for row in bad + good:
        assert type(row) is tuple
        label = row[0]
        assert type(label) is str and re.fullmatch("[a-z]+", label) and label not in labels
        labels.add(label)
    for label, source, params in bad:
        kind, name, replacement, expected = corrections[label]
        assert problems(source, params) == {(kind, name)}
        fixed = params.copy()
        if kind == "extra":
            del fixed[name]
        else:
            fixed[name] = replacement
        assert not problems(source, fixed)
        assert totals(source, fixed) == expected
    # Five indices from 2 through 6 sum to 20. The extra inspection
    # applies only at index 8 in the nine-slot dispatch example.
    hand = {"tariff": (TARIFF, 5*7 + 20 + 5*19),
            "dispatch": (DISPATCH, 4*20 + 3*11 + 13)}
    for label, source, params, expected in good:
        assert type(expected) is int and not problems(source, params)
        assert (source, expected) == hand[label]
        assert totals(source, params) == expected
    print("Eight one-key failures and two valid totals checked")


if __name__ == "__main__":
    main()
