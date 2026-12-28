"""Run small, deterministic differential tests for the comparison cache."""

from bisect import bisect_left
from gc import collect
from operator import eq, ge, gt, le, lt, ne
from random import Random
from weakref import WeakValueDictionary

import policy

MAX = (1 << 63) - 1
HUGE = 1 << 4096
OPS = (lt, le, gt, ge, eq, ne)


class Ticket:
    """An immutable reply that rejects hashing and equality tests."""

    __slots__ = ("code", "__weakref__")
    __hash__ = None

    def __init__(self, code):
        object.__setattr__(self, "code", code)

    def __setattr__(self, attr, value):
        raise TypeError("immutable")

    def __eq__(self, other):
        raise AssertionError("compared two replies")


def observe(answer):
    return type(answer), answer.code if type(answer) is Ticket else answer


def exercise(name, solve, xs, *, show=False, expected_calls=None):
    calls = 0

    def counted(x):
        nonlocal calls
        calls += 1
        return solve(x)

    query = policy.make(counted)
    saved = []
    for index, x in enumerate(xs):
        expected = observe(solve(x))
        answer = query(x)
        if observe(answer) != expected:
            raise AssertionError((name, index, x, expected, observe(answer)))
        saved.append((answer, expected))
    del query
    for index, (answer, expected) in enumerate(saved):
        if observe(answer) != expected:
            raise AssertionError(("saved", name, index, expected, observe(answer)))
    if expected_calls is not None and calls != expected_calls:
        raise AssertionError((name, "solver calls", calls, expected_calls))
    if show:
        print(f"{name}   direct {len(xs)}   distinct {len(set(xs))}   policy {calls}")
    return len(saved)


def operators():
    total = 0
    trials = 0
    for n in (-HUGE, -1, 0, 1, 5, MAX - 1, MAX, MAX + 1, HUGE):
        probes = [0, 1, 2, 5, 6, MAX // 2, MAX - 1, MAX, n - 1, n, n + 1]
        xs = sorted({x for x in probes if 0 <= x <= MAX})
        for op in OPS:
            for reverse in (True, False):
                def decision(x):
                    return op(n, x) if reverse else op(x, n)

                outcomes = [decision(x) for x in xs]
                pieces = 1 + sum(a != b for a, b in zip(outcomes, outcomes[1:]))
                for first in xs:
                    total += exercise((op.__name__, n, reverse, first), decision,
                                      [first] + xs + xs[::-1], expected_calls=pieces)
                    trials += 1
    print(f"single comparisons   {trials} streams   {total} replies")


def random_branches():
    rng = Random(88243)
    total = 0
    for case in range(24):
        edges = (-HUGE, -1, 0, 1, MAX - 1, MAX, HUGE)
        rules = tuple((rng.choice(OPS), rng.randrange(2),
                       rng.choice(edges) if rng.randrange(5) == 0 else rng.randrange(512))
                      for _ in range(127))

        def decide(x):
            state = 0
            for _ in range(10):
                op, reverse, bound = rules[state % len(rules)]
                n = bound + state % 5
                bit = op(n, x) if reverse else op(x, n)
                state = state * 2 + (2 if bit else 1)
            return Ticket(state)

        queries = [rng.randrange(520) for _ in range(250)] + [0, MAX, MAX - 1]
        total += exercise(("nested", case), decide, queries + queries[::-1])
    print(f"random nested decisions   {total} replies")


def isolated():
    def first(x):
        return False if 10 < x <= 59 else None

    def second(x):
        return Ticket(0 if 3 != x and x >= 10 else 2)

    left, right = policy.make(first), policy.make(second)
    saved = []
    for x in (0, 3, 9, 10, 11, MAX, 59, 60, 0, 3, 11):
        for query, solve in ((left, first), (right, second)):
            saved.append((query(x), observe(solve(x))))
    del left, right, query
    for answer, expected in saved:
        if observe(answer) != expected:
            raise AssertionError(("isolated", observe(answer), expected))


# Each offer has a demand window, an excluded demand, a cost and a benefit.
OFFERS = tuple((i * 61, i * 61 + 800, i * 61 + 400, i % 7 + 1, i * 5 % 23 + 1)
               for i in range(20))


def packing(demand):
    # Optimize a fixed budget over the eligible offers.
    best = [0] * 25
    for low, stop, excluded, cost, benefit in OFFERS:
        if low <= demand < stop and demand != excluded:
            for budget in range(24, cost - 1, -1):
                best[budget] = max(best[budget], benefit + best[budget - cost])
    return Ticket(tuple(best))


def mixed(x):
    if x < 32768:
        return Ticket(bisect_left(range(32768), x))
    return Ticket(32768 + bisect_left(range(32831, 65536, 64), x))


def retention(xs):
    live = WeakValueDictionary()
    calls = 0

    def monitor(x):
        nonlocal calls
        reply = mixed(x)
        calls += 1
        live[calls] = reply
        return reply

    query = policy.make(monitor)
    peak = 0
    for index, x in enumerate(xs):
        if observe(query(x)) != observe(mixed(x)):
            raise AssertionError(("retention", index, x))
        if len(live) > 128:
            collect()
        peak = max(peak, len(live))
        if peak > 128:
            raise AssertionError(("resident replies", index, peak))
    del query
    collect()
    if live:
        raise AssertionError(("retained after release", len(live)))
    print(f"residency   peak {peak}   after release {len(live)}")


def main():
    exercise("empty stream", lambda x: None, [], expected_calls=0)
    exercise("no comparisons", lambda x: None, list(range(100)) + [MAX],
             expected_calls=1, show=True)
    operators()
    random_branches()
    isolated()
    rng = Random(55197)
    demands = list(range(2048))
    rng.shuffle(demands)
    exercise("offer packing", packing, demands, show=True)

    hot = list(range(32)) + [32768 + 64 * i for i in range(32)]
    churn = []
    for step in range(36):
        churn.extend(hot[:32])
        churn.extend(x + step for x in hot[32:])
        churn.extend(range(200 + step * 40, 240 + step * 40))
    exercise("hot points and bands with cold points", mixed, churn, show=True)

    points = rng.sample(range(32768), 2048)
    exercise("cheap scattered points", mixed, points, show=True, expected_calls=2048)
    ring = [32768 + 64 * i for i in range(129)] * 4
    exercise("129 bands in order", mixed, ring, show=True, expected_calls=len(ring))

    # Exercise every active slot, age out a previous working set, then revisit it.
    warm = list(range(64)) + [32768 + 64 * i for i in range(64)]
    shift = warm * 3 + points + ring + warm[::-1] * 3
    exercise("working set change", mixed, shift, show=True)
    retention(shift + churn)
    print("All differential and release checks passed.")


if __name__ == "__main__":
    main()
