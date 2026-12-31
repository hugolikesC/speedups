"""Compare individual cable measurements with a general nested sum."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, x, y = expr
    a, b = evaluate(x, positions), evaluate(y, positions)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def enumerate_sum(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(a * x for a, x in zip(row[1:], prefix))
    return sum(enumerate_sum(bounds, expr, prefix + (index,))
               for index in range(stop))


def inspect_expr(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0, set()
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        return 1, 1, 1, {expr[1]}
    op, a, b = expr
    assert op in ("+", "-", "*")
    na, ha, da, va = inspect_expr(a)
    nb, hb, db, vb = inspect_expr(b)
    degree = da + db if op == "*" else max(da, db)
    return 1 + na + nb, 1 + max(ha, hb), degree, va | vb


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (n, 0), (0, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    size, depth, degree, variables = inspect_expr(expr)
    assert size <= 63 and depth <= 24 and degree == 1 and variables == {0, 1, 2}


def main():
    # With seed zero the two leads together measure 400, 600 and 800 mm.
    # The three horizontal spans in each tier are 450, 900 and 450 mm.
    hand = generate(0, 3)
    tier_totals = (850 + 1300 + 850, 1050 + 1500 + 1050, 1250 + 1700 + 1250)
    assert direct(*hand) == enumerate_sum(*hand) == sum(tier_totals) == 10_800

    expressions = set()
    for seed in (*range(-10, 10), 2**96 + 19, -(2**110 + 3)):
        previous = None
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert generate(seed, n) == job
            expr = job[1]
            assert previous is None or expr == previous
            previous = expr
            expressions.add(expr)
            actual = direct(*job)
            assert type(actual) is int and actual == enumerate_sum(*job), (seed, n)
            assert (actual == 0) == (n < 2)
    assert len(expressions) > 1

    large = generate(0, 10**12)
    validate(large, 10**12)
    assert large[1] == hand[1]
    print("Passed 198 small comparisons, the worked rack and large generation.")


if __name__ == "__main__":
    main()
