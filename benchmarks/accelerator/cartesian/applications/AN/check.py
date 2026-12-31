"""Validate fixture records and compare the expression with world coordinates."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, left, right = expr
    assert type(op) is str
    if op == "col":
        assert type(left) is int and 0 <= left < 2
        assert type(right) is int and 0 <= right < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    ln, ld, lt = shape(left)
    rn, rd, rt = shape(right)
    terms = lt * rt if op == "*" else lt + rt
    return 1 + ln + rn, 1 + max(ld, rd), terms


def evaluate(expr, pair):
    if type(expr) is int:
        return expr
    op, left, right = expr
    if op == "col":
        return pair[left][right]
    a, b = evaluate(left, pair), evaluate(right, pair)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def direct(tray, rack):
    start = (tray[0], tray[1], sum(tray[2:]))
    rotated = (-rack[1], rack[0], sum(rack[2:]))
    offset = (600 * 1000, 80 * 1000, 0)
    end = tuple(v + t for v, t in zip(rotated, offset))
    return sum((s - e) ** 2 for s, e in zip(start, end))


def validate(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert result == generate(seed, n)
    tables, expr = result
    assert type(tables) is tuple and len(tables) == 2
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    nodes, depth, terms = shape(expr)
    assert nodes <= 127 and depth <= 32 and terms == 34
    return tables, expr


def main():
    layouts = set()
    for seed in (0, 1, 11, 97):
        for n in (1, 4, 19):
            (tray, rack), expr = validate(seed, n)
            expected = actual = 0
            for p in tray:
                for q in rack:
                    value = evaluate(expr, (p, q))
                    distance_squared = direct(p, q)
                    assert type(value) is int and value == distance_squared
                    actual += value
                    expected += distance_squared
            assert actual == expected
        layouts.add((tray, rack))
    assert len(layouts) == 4

    (large_tray, large_rack), expr = validate(97, 8192)
    short, _ = generate(97, 19)
    assert (large_tray[:19], large_rack[:19]) == short
    for table in (large_tray, large_rack):
        low, high = sorted({row[3] for row in table})
        inside = max(abs(row[0]) for row in table if row[3] == low)
        outside = min(abs(row[0]) for row in table if row[3] == high)
        assert inside < outside
    assert max(x[2] for x in large_tray) - min(x[2] for x in large_tray) <= 200
    assert max(x[2] for x in large_rack) - min(x[2] for x in large_rack) > 15000
    for p, q in zip(large_tray[::137], large_rack[::-137]):
        assert evaluate(expr, (p, q)) == direct(p, q)
    for invalid in (0, -1, 8193, True, 1.5):
        try:
            generate(1, invalid)
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")
    print("All fixture and distance checks passed")


if __name__ == "__main__":
    main()
