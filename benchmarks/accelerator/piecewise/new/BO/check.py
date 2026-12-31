"""Check print charges against the expression and a separate dispatch ledger."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _terms, direct, generate


TESTS = {"<": operator.lt, "<=": operator.le, ">": operator.gt,
         ">=": operator.ge, "==": operator.eq, "!=": operator.ne}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(node, guards):
    if type(node) is int:
        assert -10**6 <= node <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str and node[1] in TESTS
        assert all(type(c) is int and abs(c) <= 10**30 for c in node[2:5])
        assert node[5] != node[6]
        guards.append(node[1:5])
    else:
        assert node[0] in OPS and len(node) == 3
    l, h, d = shape(node[-2], guards)
    r, k, e = shape(node[-1], guards)
    return l + r + 1, 1 + max(h, k), d + e if node[0] == "*" else max(d, e)


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2 and pair == generate(seed, n)
    assert type(pair[0]) is int and pair[0] == n
    guards = []
    size, depth, degree = shape(pair[1], guards)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(guards) == len(set(guards)) <= 6
    assert any(a for _, a, _, _ in guards)
    return pair[1]


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        return literal(yes if TESTS[op](a * x**2 + b * x + c, 0) else no, x)
    op, left, right = node
    return OPS[op](literal(left, x), literal(right, x))


def invoice(plan, local, partner):
    _, _, setup, rate, setup2, rate2 = plan
    assert local >= 0 and partner >= 0
    return (setup + rate * local if local else 0) + (setup2 + rate2 * partner if partner else 0)


def small():
    exact = crossed = False
    for i in range(384):
        n, seed = i % 96, i * 41 - 164
        tree = checked(seed, n)
        plan = _terms(seed)
        first, share = plan[:2]
        jobs = range(first, first + 2 * n, 2)
        free = -(-(share * sum(jobs)) // 100)
        expected = 0
        for x, count in enumerate(jobs):
            exact |= free == count and x + 1 < n
            crossed |= 0 < free < count
            local = min(free, count)
            free -= local
            amount = literal(tree, x)
            assert invoice(plan, local, count - local) == amount, (seed, n, x)
            expected += amount
        assert free == 0
        result = direct(n, tree)
        assert type(result) is int and result == expected, (seed, n)
    assert exact and crossed


def large():
    for n in (2_000, 2_000_000, 2_000_000_000, 2_000_000_000_000, 10**15):
        for seed in (-67, 0, 1, 2, 531):
            plan = _terms(seed)
            first, share = plan[:2]
            tree = checked(seed, n)

            def printed(k):
                last = first + 2 * (k - 1)
                return k * (first + last) // 2

            capacity = -(-(printed(n) * share) // 100)
            lo, hi = 0, n
            while hi - lo > 1:
                mid = (hi + lo) // 2
                if printed(mid) < capacity:
                    lo = mid
                else:
                    hi = mid
            assert 1 < lo < hi < n - 2
            assert printed(lo) < capacity <= printed(hi)
            for x in (0, 1, lo - 1, lo, hi, hi + 1, n - 2, n - 1):
                start, end = printed(x), printed(x + 1)
                # The intersection with each press's global copy range.
                local = min(end, capacity) - min(start, capacity)
                partner = max(end, capacity) - max(start, capacity)
                assert literal(tree, x) == invoice(plan, local, partner), (n, seed, x)


if __name__ == "__main__":
    small()
    large()
    print("Verified 384 full small queues and boundary samples on 25 larger queues.")
