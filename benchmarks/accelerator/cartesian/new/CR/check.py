"""Validate input bounds and compare with raw and corrected squared errors."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def inspect(expr, tables):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and 0 <= a < len(tables)
        assert type(b) is int and 0 <= b < 4
        return 1, 1, 1
    assert op in ("+", "-", "*")
    sa, da, ta = inspect(a, tables)
    sb, db, tb = inspect(b, tables)
    return sa + sb + 1, 1 + max(da, db), ta * tb if op == "*" else ta + tb


def value(expr, pair):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return pair[a][b]
    x, y = value(a, pair), value(b, pair)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def direct(observation, trial):
    # Form the corrected readings first, using a slope from the cold end.
    t, ref_t, h, ref_h = observation
    cold_t, warm_t, cold_h, warm_h = trial
    corrected_t = 200 * (t - cold_t) - (warm_t - cold_t) * (t - 150)
    corrected_h = 200 * (h - cold_h) - (warm_h - cold_h) * (t - 150)
    raw = (1000 * (t - ref_t))**2 + (200 * (h - ref_h))**2
    fixed = (5 * (corrected_t - 200 * ref_t))**2 + (corrected_h - 200 * ref_h)**2
    return raw - fixed


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2 and data == generate(seed, n)
    tables, expr = data
    assert type(tables) is tuple and len(tables) == 2
    for rows, size in zip(tables, (n, (n + 7) // 8)):
        assert type(rows) is tuple and len(rows) == size <= 65536
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    readings, trials = tables
    for t, ref_t, rh, ref_rh in readings:
        assert 150 <= t <= 350 and 150 <= ref_t <= 350
        assert 0 <= rh <= 1000 and 0 <= ref_rh <= 1000
    nodes, depth, terms = inspect(expr, tables)
    assert nodes <= 127 and depth <= 32 and terms == 48
    if n <= 33:
        actual = expected = 0
        for row in readings:
            for bench in trials:
                observed = value(expr, (row, bench))
                independent = direct(row, bench)
                assert observed == independent
                actual += observed
                expected += independent
        assert actual == expected
    return expr


def check():
    for seed in (0, 13, 94, 1701):
        for n in (1, 4, 8, 9, 17, 33):
            validate(seed, n)
    expr = validate(59, 8192)
    trial = (6, 14, 30, 70)
    # At 25 degrees the two corrections are 1 degree and 5 RH points.
    assert value(expr, ((250, 240, 670, 620), trial)) == 200_000_000
    assert value(expr, ((250, 250, 670, 670), trial)) == -200_000_000
    for t, dt, dh, gain in ((150, 6, 30, 72_000_000), (350, 14, 70, 392_000_000)):
        assert value(expr, ((t, t - dt, 700, 700 - dh), trial)) == gain
        # A correction twice the original error reverses its sign.
        halfway = (t, t - dt // 2, 700, 700 - dh // 2)
        assert value(expr, (halfway, trial)) == 0


if __name__ == "__main__":
    check()
