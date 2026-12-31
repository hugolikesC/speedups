"""Check the fixture subset as text and syntax data only."""

import ast
import builtins
import keyword
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases, positive


def inspect_case(source, params):
    assert type(source) is str and source.isascii() and len(source) <= 1024
    assert source.splitlines() == [source]
    assert type(params) is dict and 1 <= len(params) <= 64
    assert type(params["n"]) is int and 0 <= params["n"] <= 100
    start, stop = "sum((", ") for x in range(n))"
    assert source.startswith(start) and source.endswith(stop)
    yes, rest = source[len(start):-len(stop)].split(" if ")
    predicate, no = rest.split(" else ")
    lhs, op, zero = predicate.rsplit(" ", 2)
    assert op in {"<", "<=", "==", "!=", ">", ">="} and zero == "0"
    axx, bx, c = lhs.split(" + ")
    assert axx.endswith("*x*x") and bx.endswith("*x")
    a, b = axx[:-4], bx[:-2]
    coeffs = {a, b, c}
    assert params[a] != 0
    faults = []
    if len(coeffs) != 3:
        faults.append("coefficient reuse")

    names = set()
    words = (yes + " " + no).translate(str.maketrans("+-*", "   ")).split()
    for word in words:
        if word.isdecimal():
            assert str(int(word)) == word and int(word) <= 10**6
        elif word != "x":
            names.add(word)
    if "n" in names:
        faults.append("stop in body")
    assert params.keys() == names | coeffs | {"n"}

    for key, value in params.items():
        assert type(key) is str and key.isascii() and key.isidentifier() and key[0].isalpha()
        if keyword.iskeyword(key):
            faults.append("keyword " + key)
        elif key in vars(builtins):
            faults.append("builtin " + key)
        if type(value) is not int:
            assert type(value) is bool
            faults.append("boolean " + key)
        else:
            assert abs(value) <= (10**30 if key in coeffs else 10**6)

    # Keywords are syntax errors. The other rejected inputs still parse.
    try:
        ast.parse(source)
    except SyntaxError:
        assert any(keyword.iskeyword(k) for k in params)
    else:
        assert not any(keyword.iskeyword(k) for k in params)
    return faults, (yes, a, b, c, op, no)


def check():
    reasons = {
        "length": "builtin len",
        "slope": "builtin min",
        "hidden": "builtin int",
        "category": "keyword class",
        "loopword": "keyword while",
        "bound": "stop in body",
        "alias": "coefficient reuse",
        "boolean": "boolean len_rate",
    }
    bad, good = cases(), positive()
    assert type(bad) is tuple and len(bad) == 8
    assert type(good) is tuple and len(good) == 2
    labels = set()
    for record in bad + good:
        assert type(record) is tuple
        label = record[0]
        assert type(label) is str and label.isascii() and label.islower() and label.isidentifier()
        assert label not in labels
        labels.add(label)

    for label, source, params in bad:
        errors, _ = inspect_case(source, params)
        assert errors == [reasons[label]], (label, errors)
    for label, source, p, expected in good:
        assert type(expected) is int
        errors, parts = inspect_case(source, p)
        assert not errors
        if label == "lengthfixed":
            assert parts == ("len_rate*x + 4", "a", "b", "c", "<=", "1")
            assert (p["a"], p["b"], p["c"]) == (1, -6, 8)
            # Roots 2 and 4 are included. Four remaining slots cost one.
            total = 0
            for slot in range(p["n"]):
                total += p["len_rate"] * slot + 4 if 2 <= slot <= 4 else 1
            assert total == expected == 10 + 13 + 16 + 4
        else:
            assert label == "categoryfixed"
            assert parts == ("class_fee + x*x", "a", "b", "c", "<", "2")
            assert (p["a"], p["b"], p["c"]) == (1, -6, 5)
            # Roots 1 and 5 are excluded. Five remaining slots cost two.
            total = 0
            for slot in range(p["n"]):
                total += p["class_fee"] + slot*slot if 1 < slot < 5 else 2
            assert total == expected == 13 + 18 + 25 + 10


if __name__ == "__main__":
    check()
    print("Checks passed.")
