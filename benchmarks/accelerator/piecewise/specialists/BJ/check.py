"""Direct comparison and independent totals over affine intervals."""

import importlib.util
import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"<": operator.lt, ">=": operator.ge, "==": operator.eq}


def load(path):
    spec = importlib.util.spec_from_file_location("lease_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def holds(test, x):
    _, op, a, b, c, _, _ = test
    return TESTS[op](a * x**2 + b * x + c, 0)


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        return literal(tree[5] if holds(tree, x) else tree[6], x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def interval_total(n, tree):
    # Locate the switch directly on the supplied monotone predicate.
    test = tree[1][2][2]
    low, high = -1, n
    while high - low > 1:
        mid = (low + high) // 2
        if holds(test, mid):
            high = mid
        else:
            low = mid
    assert high == 0 or not holds(test, high - 1)
    assert high == n or holds(test, high)

    # Isolate the single inspection index and the end of the credit.
    credit, inspection = tree[2][1:]
    event = -inspection[4]
    edges = {0, n, high, -credit[4], event, event + 1}
    cuts = sorted(x for x in edges if 0 <= x <= n)
    total = 0
    for left, end in zip(cuts, cuts[1:]):
        right = end - 1
        first, last = literal(tree, left), literal(tree, right)
        middle = (left + right) // 2
        assert literal(tree, middle) + literal(tree, left + right - middle) == first + last
        twice = (end - left) * (first + last)
        assert twice % 2 == 0
        total += twice // 2
    return total, high


def check_small(work):
    count = 0
    for seed in range(-16, 16):
        _, sample = work.generate(seed, 1)
        inspection_hour = 1 - sample[2][2][4]
        # Find the first lease with the high rate starting after inspection.
        b = inspection_hour
        after = next(k for k in range(b, 2 * b + 1) if k * (k + 1) > 2 * b * (b + 1))
        for length in (0, 1, 2, 3, 4, 19, 20, 21, 118, 119, 120,
                       b - 1, b, b + 1, after - 1, after,
                       (seed * 37 + 13) % 251):
            n, tree = work.generate(seed, length)
            actual = solve(n, tree)
            assert type(actual) is int
            expected, index = interval_total(n, tree)
            assert actual == work.direct(n, tree) == expected, (seed, n)
            if n == after - 1:
                assert index + 1 == b
            if n == after:
                assert index + 1 == b + 1
            count += 1
    return count


def check_large(work):
    limit = 10**15
    lengths = {limit: None, limit - 1: None, 10**12 + 91: None, 2**32: None}
    # This recurrence preserves n(n+1) = 2h(h+1). On the tie the higher
    # rate begins at h. Extending the lease by one defers it to h+1.
    n, h = 3, 2
    while n <= limit:
        assert n * (n + 1) == 2 * h * (h + 1)
        lengths[n - 1] = h
        lengths[n] = h
        if n < limit:
            lengths[n + 1] = h + 1
        n, h = 3 * n + 4 * h + 3, 2 * n + 3 * h + 2
    count = 0
    for seed in (-39, 0, 1, 92):
        for n, transition_hour in lengths.items():
            _, tree = work.generate(seed, n)
            expected, index = interval_total(n, tree)
            if transition_hour is not None:
                assert index + 1 == transition_hour, (n, transition_hour)
            actual = solve(n, tree)
            assert type(actual) is int and actual == expected, (seed, n)
            count += 1
    return count


if __name__ == "__main__":
    workload = load(sys.argv[1])
    small = check_small(workload)
    controls = check_large(workload)
    print(f"Verified {small} direct comparisons and {controls} interval controls.")
