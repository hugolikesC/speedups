"""Exhaustive probe checks and stateful tests for experiment.py."""

from experiment import Reuse, _runs, direct


class Tape:
    def __init__(self, values):
        self.values = values
        self.reads = []

    def __len__(self):
        return len(self.values)

    def __getitem__(self, i):
        self.reads.append(i)
        return self.values[i]


def probe_checks():
    trials = 0
    for n in range(11):
        old = (True,) * n
        for mask in range(1 << n):
            values = tuple(bool(mask & (1 << i)) for i in range(n))
            for b in range(1, 7):
                for phase in range(b):
                    tape = Tape(values)
                    runs, p = _runs(old, tape, b, phase)
                    seen = set(tape.reads)
                    assert p == len(tape.reads) == len(seen)
                    hits = [i for lo, hi in runs for i in range(lo, hi)]
                    assert hits == sorted(i for i in seen if values[i])
                    assert all(0 <= lo < hi <= n and
                               (lo == 0 or not values[lo-1]) and
                               (hi == n or not values[hi]) for lo, hi in runs)
                    assert all(any(i in seen for i in range(j, j + b))
                               for j in range(n - b + 1))
                    windows = (n + b - 1) // b
                    assert p - len(hits) <= windows + len(runs)
                    assert len(runs) <= windows
                    assert sum(values) - len(hits) <= n - n // b
                    trials += 1
    return trials


def state_checks():
    called = []

    def build(plan, i, page):
        called.append(i)
        return plan[0], i, page[0]

    one, two = Reuse(build, 3), Reuse(build, 3)
    plan, other = (0,), (1,)
    pages = tuple((j,) for j in range(12))
    copies = tuple(tuple([j]) for j in range(12))
    assert all(a is not b for a, b in zip(pages, copies))
    saved = []

    def step(engine, version, data, expected_calls=None):
        expected = direct(build, version, data)
        called.clear()
        got = engine.run(version, data)
        assert got == expected and called == sorted(set(called))
        if expected_calls is not None:
            assert len(called) == expected_calls
        saved.append((got, expected))
        return got

    first = step(one, plan, pages, 12)
    step(two, other, pages, 12)
    assert step(one, plan, pages, 0) is first
    assert step(one, plan, tuple(list(pages)), 0) is first
    step(one, other, pages, 12)
    step(one, plan, pages, 12)
    step(two, other, pages, 0)
    step(one, tuple([0]), pages, 12)
    step(one, plan, pages, 12)
    step(one, plan, copies, 12)
    changed = copies[:5] + ((-1,),) + copies[6:]
    step(one, plan, changed, 1)
    step(one, plan, changed[:7], 0)
    step(one, plan, changed, 5)
    step(one, plan, changed[::-1], 12)
    step(one, plan, (), 0)
    step(one, plan, pages, 12)
    del one, two
    assert all(actual == expected for actual, expected in saved)


if __name__ == "__main__":
    state_checks()
    print("State checks passed. Probe patterns checked", probe_checks())
