"""Standalone ordered predecessor comparison. Optional --target adds experiment.Reuse."""

from dataclasses import dataclass
from itertools import product
import sys


def tickets(plan, aisle, page):
    """Preserve line order, including repeated SKUs, on a warehouse pick ticket."""
    return aisle, tuple((sku, *divmod(quantity, plan[sku % len(plan)]))
                        for sku, quantity in page)


class Meter:
    def __init__(self):
        self.calls = self.visits = 0
        self.order = []

    def __call__(self, plan, i, page):
        self.order.append(i)
        self.calls += 1
        self.visits += len(page)
        return tickets(plan, i, page)


@dataclass
class Work:
    plan_tests: int = 0
    root_tests: int = 0
    probes: int = 0
    runs: int = 0
    emitted: int = 0
    saves: int = 0
    gap_updates: int = 0
    backwards: int = 0


class Predecessor:
    """Dense streaming identity check, optionally backing off after consecutive misses."""

    def __init__(self, build, backoff=False):
        self.build = build
        self.backoff = backoff
        self.last = None
        self.counts = Work()

    def run(self, plan, pages):
        c = self.counts
        prev = self.last
        if prev is not None:
            c.plan_tests += 1
        if prev is None or prev[0] is not plan:
            result = tuple(self.build(plan, i, page) for i, page in enumerate(pages))
        else:
            c.root_tests += 1
            _, old, answers = prev
            if pages is old:
                return answers
            limit = min(len(pages), len(old))
            prefix = 0
            while prefix < limit:
                c.probes += 1
                if pages[prefix] is not old[prefix]:
                    break
                prefix += 1
            if prefix == len(pages) == len(old):
                result = answers
            else:
                result = tuple(self._emit(plan, pages, old, answers, prefix, limit))
        if prev is None or result is not prev[2]:
            c.emitted += len(result)
        c.saves += 1
        self.last = plan, pages, result
        return result

    def _emit(self, plan, pages, old, answers, prefix, limit):
        c = self.counts
        for i in range(prefix):
            yield answers[i]
        if prefix < limit:
            yield self.build(plan, prefix, pages[prefix])
        cursor = prefix + 1
        if not self.backoff:
            for i in range(cursor, limit):
                c.probes += 1
                if pages[i] is old[i]:
                    yield answers[i]
                else:
                    yield self.build(plan, i, pages[i])
        else:
            # The first mismatch already caused a step of one.
            probe, gap = cursor, 2
            while probe < limit:
                c.probes += 1
                if pages[probe] is old[probe]:
                    left = probe
                    while left > cursor:
                        c.probes += 1
                        c.backwards += 1
                        if pages[left - 1] is not old[left - 1]:
                            break
                        left -= 1
                    for i in range(cursor, left):
                        yield self.build(plan, i, pages[i])
                    for i in range(left, probe + 1):
                        yield answers[i]
                    cursor = probe + 1
                    probe = cursor
                    if gap != 1:
                        gap = 1
                        c.gap_updates += 1
                else:
                    for i in range(cursor, probe + 1):
                        yield self.build(plan, i, pages[i])
                    cursor = probe + 1
                    probe += gap
                    gap = min(16, gap * 2)
                    c.gap_updates += 1
            for i in range(cursor, limit):
                yield self.build(plan, i, pages[i])
        for i in range(limit, len(pages)):
            yield self.build(plan, i, pages[i])


def engines(target):
    result = {"dense": Predecessor(Meter()), "backoff": Predecessor(Meter(), True)}
    if target:
        result["stride16"] = target(Meter(), 16)
    return result


def verify(engine, plan, pages, expected):
    order = engine.build.order
    order.clear()
    result = engine.run(plan, pages)
    assert result == expected and order == sorted(set(order))
    return result


def page(serial):
    return tuple(((serial + k) % 7, 1 + (19 * serial + k) % 211)
                 for k in range(12))


def changes(case, job, i):
    if case == "cold":
        return True
    if case == "mixed" and job <= 8:
        return True
    if case in ("stripe", "mixed"):
        return i % 16 == 0
    if case == "scattered":
        return (17 * i + 5 * job) % 11 < 2
    if case == "burst":
        return i % 32 < 6
    if case == "head":
        return i < 16 or i % 16 == 15
    raise ValueError(case)


def compare(case, target):
    methods = engines(target)
    plan = (6, 8, 12)
    pages = ()
    fresh = 0
    baseline = Meter()
    saved = []
    for job in range(17):
        items = []
        for i in range(128):
            if not job or changes(case, job, i):
                items.append(page(fresh))
                fresh += 1
            else:
                items.append(pages[i])
        pages = tuple(items)
        expected = tuple(baseline(plan, i, p) for i, p in enumerate(pages))
        for engine in methods.values():
            saved.append((verify(engine, plan, pages, expected), expected))

    print(case, "fresh", fresh, "direct", baseline.calls, baseline.visits)
    for name, engine in methods.items():
        c = engine.counts
        assert (c.plan_tests, c.root_tests, c.saves, c.emitted) == (16, 16, 17, 2176)
        print(name, engine.build.calls, engine.build.visits, c.probes, c.runs,
              getattr(c, "gap_updates", 0), getattr(c, "backwards", 0),
              c.emitted - engine.build.calls)
    del methods, engine
    assert all(got == expected for got, expected in saved)


def checks(target):
    methods = engines(target)
    a, b = (5, 9), (6, 8)
    p, q, r = (page(i) for i in range(3))
    original = (p, q, p, r)
    copied = tuple(tuple(list(x)) for x in original)
    saved = []
    for plan, pages in ((a, ()), (a, original), (a, original), (a, tuple(list(original))),
                        (a, copied), (a, original[::-1]), (b, original), (b, (q,)),
                        (b, original * 6), (b, ()), (a, (r, r, p))):
        expected = tuple(tickets(plan, i, x) for i, x in enumerate(pages))
        for engine in methods.values():
            saved.append((verify(engine, plan, pages, expected), expected))
    del methods, engine
    assert all(result == expected for result, expected in saved)

    trials = 0
    for n in range(9):
        old = (p,) * n
        first = tuple(tickets(a, i, p) for i in range(n))
        for new in product((p, q), repeat=n):
            expected = tuple(tickets(a, i, x) for i, x in enumerate(new))
            for engine in engines(target).values():
                answer = verify(engine, a, old, first)
                verify(engine, a, new, expected)
                assert engine.counts.probes <= n and answer == first
            trials += 1
    print("passed", trials, "masks and 11 stateful requests per method")


def periodic(target):
    """Check the fixed-stripe discovery formula over one phase cycle."""
    plan = (3, 6)
    p, q = page(0), page(1)
    count = 0
    for stride, blocks in product((2, 3, 4, 5, 8, 16, 31), (1, 2, 4, 9)):
        n = stride * blocks
        engine = target(Meter(), stride)
        for job in range(stride + 1):
            pages = tuple(q if job % 2 and i % stride == 0 else p for i in range(n))
            expected = tuple(tickets(plan, i, x) for i, x in enumerate(pages))
            verify(engine, plan, pages, expected)
        hits = (stride - 1) ** 2
        assert engine.build.calls == (stride + 1) * n - hits
        assert engine.counts.probes == n + hits
        count += 1
    print("passed", count, "periodic width and length pairs")


def main():
    target = None
    if sys.argv[1:] == ["--target"]:
        from experiment import Reuse
        target = Reuse
    checks(target)
    if target:
        periodic(target)
    print("method calls visits probes run_pairs gap_updates backward_probes old_slots")
    for case in ("stripe", "scattered", "burst", "cold", "mixed", "head"):
        compare(case, target)


if __name__ == "__main__":
    main()
