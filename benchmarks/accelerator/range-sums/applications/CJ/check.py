"""Check the loop schema, expression semantics and physical distances."""

from itertools import combinations
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_expr(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, {node[1]}
    op, left, right = node
    assert op in ("+", "-", "*")
    na, ha, da, va = inspect_expr(left)
    nb, hb, db, vb = inspect_expr(right)
    degree = da + db if op == "*" else max(da, db)
    return na + nb + 1, 1 + max(ha, hb), degree, va | vb


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (n, 0), (0, 0, 1))
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    count, depth, degree, variables = inspect_expr(expr)
    assert count <= 63 and depth <= 24 and degree == 2
    assert variables == {0, 1, 2}


def tiny(bounds, expr):
    arithmetic = {"+": add, "-": sub, "*": mul}

    def evaluate(node, indices):
        if type(node) is int:
            return node
        if node[0] == "var":
            return indices[node[1]]
        op, a, b = node
        return arithmetic[op](evaluate(a, indices), evaluate(b, indices))

    def walk(indices):
        if len(indices) == len(bounds):
            return evaluate(expr, indices)
        spec = bounds[len(indices)]
        stop = spec[0] + sum(a * b for a, b in zip(spec[1:], indices))
        assert 0 <= stop <= 8
        return sum(walk(indices + (i,)) for i in range(stop))

    return walk(())


def chart(n, expr):
    # Build full distances for actual front tooth counts, then compare pairs.
    wheel = expr[1][1]
    start = expr[1][2][1]
    step = expr[1][2][2][1]
    teeth = expr[2][1]
    total = 0
    for rpm in range(start, start + n * step, step):
        distances = []
        for front in range(30, 30 + n * teeth, teeth):
            chain_links = 15 * rpm * front
            turns = chain_links // 15
            assert turns * 15 == chain_links
            distances.append(turns * wheel)
        total += sum(abs(a - b) for a, b in combinations(distances, 2))
    return total


def main():
    # Rings 30, 31 and 32 have pairwise gaps 1, 2 and 1. At 60, 65 and
    # 70 rpm with a 2000 mm wheel this gives 4 * 195 * 2000 mm.
    example = (((3,), (3, 0), (0, 0, 1)),
               ("*", ("*", 2000, ("+", 60, ("*", 5, ("var", 0)))),
                ("*", 1, ("-", ("var", 1), ("var", 2)))))
    validate(example, 3)
    assert direct(*example) == tiny(*example) == chart(3, example[1]) == 1_560_000

    distinct = set()
    for seed in (*range(24), -2**70):
        formula = generate(seed, 0)[1]
        distinct.add(formula)
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == formula
            answer = direct(*job)
            assert type(answer) is int
            assert answer == tiny(*job) == chart(n, formula), (seed, n)
            assert (answer == 0) == (n < 2)
    assert len(distinct) > 1
    validate(generate(17, 10**12), 10**12)
    print("Hand example, 225 small cases and maximum-size generation passed")


if __name__ == "__main__":
    main()
