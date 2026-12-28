"""Run python3 -B check.py PATH_TO_TRIAL_PY against the reviewed module."""

import importlib.util
import sys
from itertools import product
from random import Random

from competitor import competitor, _schedule


def exact(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(exact(x, y) for x, y in zip(a, b))
    return type(a) in (int, str) and a == b


def verify(ref, job):
    expected = ref.direct(job)
    assert exact(ref.strong(job), expected)
    assert exact(ref.optimized(job), expected)
    got = competitor(job)
    assert exact(got, expected)
    return got, expected


def report(name, job):
    _, root, nodes, wanted = job
    high = max(wanted, default=0)
    closure = set()
    for i in wanted:
        while i and i not in closure:
            closure.add(i)
            i = nodes[i - 1][0]
    slots = [root] + [None] * high
    order = _schedule(nodes, wanted, slots)
    assert closure.issubset(order)
    assert list(order) == sorted(set(order))
    print(name, len(wanted), high, len(closure), high - slots.count(None), len(order))


def edges(ref):
    for tag, root in (("jobs", 17), ("draft", ""), ("drawing", (1, 1, 2, 1, -1, 5))):
        verify(ref, (tag, root, (), ()))
        verify(ref, (tag, root, (), (0,) * 11))
    verify(ref, ("jobs", 0, ((0, (2, 5)), (1, (0, 3)), (1, (12, 4))), (3, 2, 3, 0)))
    verify(ref, ("draft", "abcdef", ((0, (0, "AB")), (1, (1, "XX")), (1, (6, "")),
                                     (2, (0, "abcdef"))), (4, 3, 2, 1, 3, 0)))
    chain = tuple((i, (i % 7, i % 3)) for i in range(1700))
    verify(ref, ("jobs", 5, chain, (1700, 0, 1699, 1700)))
    # Every possible parent assignment of six nodes, all requested out of order.
    for parents in product(*(range(i) for i in range(1, 7))):
        nodes = tuple((p, (3 * i % 7, i % 4)) for i, p in enumerate(parents))
        verify(ref, ("jobs", 4, nodes, (3, 2, 5, 0, 6, 5, 4, 1, 6)))

    # A deep prefix followed by a shallow tail should trigger a second check.
    nodes = tuple((i if i < 128 else 0, (0, 1)) for i in range(1024))
    wanted = tuple(range(16, 129, 16)) + tuple(range(993, 1025))
    job = ("jobs", 0, nodes, wanted)
    verify(ref, job)
    report("misleading-prefix", job)
    verify(ref, ("jobs", 0, nodes, wanted[::-1]))
    # A shallow middle is still invisible to both end samples.
    wanted = tuple(range(16, 65, 16)) + tuple(range(993, 1025)) + tuple(range(80, 129, 16))
    job = ("jobs", 0, nodes, wanted)
    verify(ref, job)
    report("misleading-ends", job)


def generated(ref, seed):
    rand = Random(seed).random

    def draw(n):
        return int(n * rand())

    for size in (1, 7, 8, 9, 17, 65, 127):
        for tag, root in (("jobs", 13), ("draft", "aB! " * 8),
                          ("drawing", (2, -1, 3, 4, 20, -30))):
            rows = []
            for i in range(size):
                if tag == "jobs":
                    arg = draw(400), draw(30)
                elif tag == "draft":
                    start = draw(33)
                    arg = start, chr(65 + draw(26)) * draw(33 - start)
                else:
                    arg = tuple(draw(7) - 3 for _ in range(6))
                rows.append((draw(i + 1), arg))
            q = tuple(draw(size + 1) for _ in range(35))
            for reads in (q[:1], q[:7], q[:8], q, tuple(range(size + 1)), (size,) * 80):
                verify(ref, (tag, root, tuple(rows), reads))


def main(path):
    spec = importlib.util.spec_from_file_location("subject", path)
    ref = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    print("case requests highest-ID closure marked evaluated")
    saved = []
    for seed in (1, 2):
        cases = ref.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for name, job in cases.items():
            saved.append(verify(ref, job))
            report(f"{name}-{seed}", job)
        generated(ref, seed)
    edges(ref)
    for got, expected in saved:
        assert exact(got, expected)
    print("All ordered replies and exact types passed.")


if __name__ == "__main__":
    main(sys.argv[1])
