"""Run via python -B trial.py --check. No elapsed clock is read."""

from collections import Counter
from copy import deepcopy
from itertools import count, permutations, product
import json


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _reject(action):
    try:
        action()
    except ValueError:
        return
    raise ValueError("Bad record or reply accepted")


def _small(t, ce):
    m = t.m
    # Equal hashes for unequal integers, duplicate keys, empty sources and
    # zero capacity. The literal reference uses neither index nor a map.
    for n in range(5):
        for rows in product((-1, -2), repeat=n):
            for q in range(4):
                for wants in product((-1, -2, None), repeat=q):
                    expect = tuple(next((i for i, row in enumerate(rows) if row == w), -1)
                                   for w in wants)
                    for k in sorted({0, n // 2, n}):
                        samples = ((rows, wants, k),)
                        for method in m.METHODS:
                            m.require(m.run(method, ce, t.w.identity, samples), (expect,))
                        m.work(t.w.identity, samples, (expect,), ce)
    _reject(lambda: m.require(((False,),), ((0,),)))
    _reject(lambda: m.require(([-1],), ((-1,),)))


def _schedule(t):
    for i in range(len(t.w.cases())):
        schedule = t.orders(i)
        names = set(t.m.METHODS)
        for order in schedule:
            _check(set(order) == names and len(order) == len(names), "Methods lost")
        for start in (1, 7):
            block = schedule[start:start + 6]
            _check(all(len(set(col)) == 6 for col in zip(*block)), "Position imbalance")
            pairs = Counter((a, b) for row in block for a, b in zip(row, row[1:]))
            _check(pairs == Counter(permutations(names, 2)), "Predecessor imbalance")


def _inputs(t, ce):
    seen = {}
    for case in t.w.cases():
        domain, regime, seed, cap = case
        samples = t.w.generate(*case)
        key = t.w.KEYS[domain]
        for j, (rows, wants, k) in enumerate(samples):
            size = len(rows)
            _check(size == t.w.SIZES[domain] and k == (size if cap == "full" else size // 4),
                   "Wrong table budget")
            prev = seen.setdefault((domain, regime, seed, j), (rows, wants))
            _check((rows, wants) == prev, "Different budgets got different inputs")
            keys = tuple(map(key, rows))
            _check(len(set(keys)) == size * 7 // 8, "Unexpected duplicate count")
            _check(len(wants) == (2 if regime == "pair" else 32), "Wrong request count")
            found = [keys.index(w) for w in wants if w in keys]
            missing = set(wants) - set(keys)
            expected = {"cold": (32, 0), "reuse": (6, 1), "pair": (2, 2), "spike": (32, 1)}
            _check((len(set(wants)), len(missing)) == expected[regime], "Wrong regime")
            if regime == "spike":
                _check(max(found) < size // 8, "Head request escaped")
    case = t.w.cases()[0]
    samples = t.w.generate(*case)
    reference = t.m.oracle(t.w.KEYS[case[0]], samples)
    fake = count(0, 7).__next__
    simulated = t.timed(ce, case[0], samples, reference, t.orders(0), fake)
    _check(simulated == [[7] * 6] * 13, "Synthetic clock layout")


def run(t, ce):
    _small(t, ce)
    _schedule(t)
    _inputs(t, ce)
    first = json.loads(t._bytes(t.collect(ce)))
    _reject(lambda: t.verify(first))
    t.verify(first, ce, synthetic=True)
    for field, target in (("ns", [0, 0]), ("answers", [0, 0]),
                          ("order", [1, 1]), ("work", ["ce", 0])):
        bad = deepcopy(first)
        bad["trials"][0][field][target[0]][target[1]] = True
        _reject(lambda: t.verify(bad, synthetic=True))
    _reject(lambda: t._unique([("a", 1), ("a", 2)]))

    import tables
    first["host"].update(python=[3, 13, 0], gil=True, implementation="cpython")
    second = deepcopy(first)
    second["host"]["python"] = [3, 15, 0]
    markdown = tables.render(first, second, synthetic=True)
    _check("3.13.0" in markdown and "3.15.0" in markdown and "Peak CE" in markdown,
           "Incomplete report")
