"""Check each isolated defect against one of two hand-verified templates."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases, positive


def schema(rows, size, arity, labels):
    assert type(rows) is tuple and len(rows) == size
    for row in rows:
        assert type(row) is tuple and len(row) == arity
        label, source, params = row[:3]
        assert type(label) is str and label.isascii() and label.isidentifier()
        assert label.islower() and label not in labels
        labels.add(label)
        assert type(source) is str and source.isascii() and len(source) <= 1024
        assert source.splitlines() == [source]
        assert type(params) is dict and 1 <= len(params) <= 64
        for name, value in params.items():
            assert type(name) is str and name.isascii() and name.isidentifier()
            assert type(value) in (int, bool, float)
        if arity == 4:
            assert type(row[3]) is int and 0 <= params["n"] <= 100
            assert all(type(value) is int for value in params.values())


def check_controls(window, launch):
    _, source, p, expected = window
    assert source == "sum((fee + 2*x if a*x*x + b*x + c <= 0 else fee + 9) for x in range(n))"
    assert p == dict(n=10, fee=10**6, a=1, b=-8, c=12)
    total = 0
    for x in range(p["n"]):
        inside = p["a"] * x * x + p["b"] * x + p["c"] <= 0
        total += p["fee"] + (2 * x if inside else 9)
    # (x-2)(x-6) includes five slots with average index four.
    assert total == expected == 10 * 10**6 + 5 * 2 * 4 + 5 * 9

    _, source, p, expected = launch
    assert source == "sum((200 + x if lead*x*x + rise*x + bias < 0 else -1000000) for x in range(n))"
    assert p == dict(n=7, lead=-10**30, rise=10**30, bias=0)
    total = 0
    for x in range(p["n"]):
        paid = p["lead"] * x * x + p["rise"] * x + p["bias"] < 0
        total += 200 + x if paid else -1000000
    # x(1-x) is zero at both launch slots and negative for indices 2 to 6.
    assert total == expected == -2 * 10**6 + 5 * (200 + 4)


def main():
    invalid, controls = cases(), positive()
    labels = set()
    schema(invalid, 8, 3, labels)
    schema(controls, 2, 4, labels)
    window, launch = controls
    check_controls(window, launch)
    errors = {
        "boolean_stop": (window, "n", True),
        "excess_stop": (window, "n", 10**15 + 1),
        "fractional_fee": (window, "fee", 125.5),
        "excess_fee": (window, "fee", 10**6 + 1),
        "low_coefficient": (launch, "lead", -10**30 - 1),
    }
    changes = {
        "fractional_literal": ("200 +", "200.5 +"),
        "excess_credit": ("-1000000", "-1000001"),
        "true_division": ("+ x if", "+ x / 2 if"),
    }
    assert {row[0] for row in invalid} == errors.keys() | changes.keys()
    for label, source, p in invalid:
        if label in errors:
            control, key, value = errors[label]
            assert source == control[1]
            assert p == {**control[2], key: value}
            assert type(p[key]) is type(value)
            assert all(type(v) is int for k, v in p.items() if k != key)
        else:
            old, new = changes[label]
            left, sep, right = launch[1].partition(old)
            assert sep and source == left + new + right
            assert p == launch[2] and all(type(v) is int for v in p.values())


if __name__ == "__main__":
    main()
