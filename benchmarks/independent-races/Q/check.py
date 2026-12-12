"""Check the reconciliation procedures, optionally timing each in isolation."""

import argparse
from functools import partial
from itertools import combinations, product
from random import Random
from statistics import median
from time import process_time_ns
from types import GeneratorType

if __package__:
    from .fixtures import _direct, _leaps, _ranges, cases
else:
    from fixtures import _direct, _leaps, _ranges, cases


def merge(a, b):
    """Independent scalar merge without hashing, range shortcuts or seeks."""
    i = j = count = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            count += 1
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return count


def same(value, expected):
    if type(value) is not int or value != expected:
        raise AssertionError((value, expected))


def drain(g, limit):
    for _ in range(limit + 1):
        try:
            signal = next(g)
        except StopIteration as done:
            return done.value
        if signal is not None:
            raise AssertionError("unexpected checkpoint value")
    raise AssertionError("no termination within the progress bound")


def check_pair(a, b):
    target = merge(a, b)
    same(_direct(a, b), target)
    limit = (len(a) + 255) // 256 + (len(b) + 255) // 256
    same(drain(_ranges(a, b), limit), target)
    same(drain(_leaps(a, b), (len(a) + len(b)) // 32), target)


def edge_tests():
    small = [s for k in range(8) for s in combinations(range(-3, 4), k)]
    for a, b in product(small, repeat=2):
        check_pair(a, b)
    for n in (31, 32, 33, 255, 256, 257, 2047, 2048, 2049, 4095, 4096, 4097, 8193):
        a = tuple(3 * i - 111 for i in range(n))
        for b in ((), a, (a[-1],), (a[-1] - 1, a[-1] + 1),
                  tuple(range(-120, 3 * n - 100)), tuple(range(-98, 3 * n, 7))):
            check_pair(a, b)
            check_pair(b, a)


def complete(factory):
    g = factory()
    try:
        while True:
            next(g)
    except StopIteration as done:
        return done.value


def measure(direct, factories, target):
    calls = {"direct": direct, **{k: partial(complete, f) for k, f in factories.items()}}
    samples = {k: [] for k in calls}
    order = list(calls)
    rng = Random(315)
    for trial in range(8):
        rng.shuffle(order)
        for k in order:
            start = process_time_ns()
            value = calls[k]()
            elapsed = process_time_ns() - start
            same(value, target)
            if trial:
                samples[k].append(elapsed / 1000)
    print("  median CPU µs", {k: round(median(v), 2) for k, v in samples.items()})


def check(seed, times):
    edge_tests()
    rows = list(cases(seed))
    if len(rows) != 3 or len({name for name, _, _ in rows}) != 3:
        raise AssertionError("expected three distinct requests")
    for name, direct, factories in rows:
        if type(factories) is not dict or tuple(factories) != ("ranges", "leaps"):
            raise AssertionError("inconsistent methods")
        a, b = direct.args
        for log in (a, b):
            if len(log) != 12288 or any(type(x) is not int for x in log):
                raise AssertionError("unexpected input")
            if any(x >= y for x, y in zip(log, log[1:])):
                raise AssertionError("log must be strictly increasing")
        target = merge(a, b)
        same(direct(), target)
        for factory in factories.values():
            if any(x is not y for x, y in zip(direct.args, factory.args, strict=True)):
                raise AssertionError("different requests")
            first, other = factory(), factory()
            if type(first) is not GeneratorType or first is other:
                raise AssertionError("expected a fresh generator")
            if next(first) is not None or next(other) is not None:
                raise AssertionError("invalid checkpoint")
            other.close()
            same(drain(first, len(a) + len(b)), target)
            same(complete(factory), target)
        print(name, "verified", target, "shared receipts")
        if times:
            measure(direct, factories, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=29)
    parser.add_argument("--times", action="store_true")
    args = parser.parse_args()
    check(args.seed, args.times)
