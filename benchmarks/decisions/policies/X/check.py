"""Differential checks and solver call counts, with no timing."""

import operator
from random import Random
from weakref import ref

from policy import make


LAST = (1 << 63) - 1


class Answer:
    """An immutable reply that cannot be used as a dictionary key or flag."""
    __slots__ = ("payload", "__weakref__")
    __hash__ = None

    def __init__(self, payload):
        object.__setattr__(self, "payload", payload)

    def forbidden(self, *args):
        raise AssertionError("answer inspected or modified")

    __setattr__ = __delattr__ = __eq__ = __ne__ = __bool__ = forbidden
    __lt__ = __gt__ = __le__ = __ge__ = forbidden


def same(a, b, context):
    if type(a) is not type(b):
        raise AssertionError((context, type(a), type(b)))
    if type(a) is Answer:
        same(a.payload, b.payload, context)
    elif type(a) is tuple:
        if len(a) != len(b):
            raise AssertionError((context, len(a), len(b)))
        for left, right in zip(a, b):
            same(left, right, context)
    elif a != b:
        raise AssertionError((context, a, b))


def compare(solve, values, name=None):
    calls = 0

    def counted(x):
        nonlocal calls
        calls += 1
        return solve(x)

    apply = make(counted)
    saved = []
    for i, x in enumerate(values):
        expected = solve(x)
        reply = apply(x)
        same(reply, expected, (name, i, x))
        saved.append((reply, expected))
    del apply
    for reply, expected in reversed(saved):
        same(reply, expected, "saved")
    if name:
        print(name, "evaluations", calls, "direct", len(values),
              "distinct inputs", len(set(values)))
    assert calls <= len(values)


def comparisons():
    values = (0, 1, 2, 6, 7, 8, LAST // 2, LAST // 2 + 1, LAST - 1, LAST)
    for op in (operator.lt, operator.le, operator.eq, operator.ne, operator.gt, operator.ge):
        for k in (-(1 << 1024), -1, *values, LAST + 1, 1 << 1024):
            for sequence in (values, values[::-1]):
                compare(lambda x: op(x, k), sequence)
                compare(lambda x: op(k, x), sequence)
    for value in (None, False, (), 0):
        compare(lambda x: value, values)


def nested(x):
    if 0 <= x < 12:
        if 4 != x and x != 7:
            return False
        return 0
    limit = 77 if x <= 90 else 130
    if limit == x:
        return None
    if x == LAST:
        return ()
    return Answer((limit, x > limit, limit - 2 >= x))


def cargo(limit):
    # Load in priority order. Later comparisons depend on earlier choices.
    weights = (710, 325, 550, 480, 950, 270, 340, 415, 880, 265, 390, 625)
    used, selected = 0, []
    for i, weight in enumerate(weights):
        if used + weight <= limit:
            used += weight
            selected.append(i)
    return Answer((used, tuple(selected)))


def rank(x):
    left, right = 0, 4096
    while left < right:
        mid = (left + right) // 2
        if x < mid:
            right = mid
        else:
            left = mid + 1
    return Answer(left)


def tier(x):
    for i in range(1, 401):
        if x < 100 * i:
            return Answer(i)
    return Answer(401)


def pressure():
    # Each input has its own result, so references count distinct replies.
    engine = make(rank)
    refs = []
    for x in range(320):
        refs.append(ref(engine(x)))
        assert sum(r() is not None for r in refs) <= 128
    del engine
    assert not any(r() is not None for r in refs)

    a, b = make(nested), make(cargo)
    for x in (1, 4, 7, 12, 77, LAST, 130, 6, 0):
        same(a(x), nested(x), x)
        same(b(x), cargo(x), x)


def main():
    comparisons()
    pressure()
    compare(nested, (0, 3, 5, 4, 7, 6, 8, 77, 78, 12, LAST, 130, 129))
    for seed in (1, 2):
        rng = Random(seed)
        compare(nested, tuple(rng.randrange(180) for _ in range(500)))
        compare(rank, tuple(rng.randrange(4096) for _ in range(600)), "scattered")
    compare(cargo, tuple(range(2000, 3000, 2)) + tuple(range(2999, 1999, -2)),
            "manifest sweep")
    compare(tier, tuple(range(0, 1000, 100)) + tuple(range(975, 900, -1)),
            "turnaround")
    compare(tier, tuple(100 * i + j for i in range(360) for j in (0, 1, 0)) * 2,
            "protected turnover")
    compare(rank, tuple(range(129)) * 4, "capacity cycle")
    compare(nested, (0, 4, 7, 77, 130, LAST) * 100, "exact repeats")
    print("ok")


if __name__ == "__main__":
    main()
