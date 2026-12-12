"""Single-execution checks, simulated clocks, edge cases and independent examples."""

import argparse
from collections import Counter
import json
from random import Random

if __package__:
    from .portfolio import Portfolio
    from .cases import CASES, _patterns, by_pattern, by_literals
else:
    from portfolio import Portfolio
    from cases import CASES, _patterns, by_pattern, by_literals


def require(condition, why):
    if not condition:
        raise AssertionError(why)


def reject(error, operation):
    try:
        operation()
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


class Simulation:
    def __init__(self, k, **options):
        self.now = 0
        self.log = []
        self.portfolio = Portfolio([self.method(i) for i in range(k)],
                                   clock=lambda: self.now, **options)

    def method(self, i):
        def invoke(request):
            costs, result = request
            self.log.append(i)
            self.now += costs[i]
            return result
        return invoke

    def step(self, costs, key=None):
        n = len(self.log)
        token = object()
        answer = self.portfolio.run((costs, token), key=key)
        require(answer is token, "Changed return value")
        require(len(self.log) == n + 1, "Expected exactly one execution")
        return self.log[-1]


def stationary():
    for k in range(2, 9):
        costs = tuple(100 + 15 * (k - i - 1) for i in range(k))
        n = 3000
        sim = Simulation(k, max_gap=4096)
        for _ in range(n):
            sim.step(costs)
        require(sim.log[:k] == list(range(k)), "Initialization order")
        stats = sim.portfolio.stats
        require(stats.initial == k and stats.switches == 0, "Stable order changed")
        require(stats.challenges <= (n - k) // 8, "Too many challenges")
        require(sum(stats.calls) == n and sum(stats.elapsed_ns) == sim.now, "Accounting")
        require((sim.now - sum(costs) - (n - k) * 100) * 32 <= (n - k) * 100,
                "Stable excess exceeded model bound")
        for j in range(k - 1):
            gap = (32 * (k - 1) * costs[j] + 99) // 100
            require(stats.calls[j] - 1 <= (n - k) // gap, "Cost-scaled gap")


def changes():
    sim = Simulation(2)
    for _ in range(20):
        sim.step((10, 100))
    for _ in range(20):
        sim.step((100, 10))
    require(sim.log[20:24] == [0, 0, 1, 1], "Slowdown response")
    require(sim.portfolio.stats.slowdowns == sim.portfolio.stats.switches == 1,
            "Change was not recognized")
    # A dormant method can get faster without changing current observations.
    sim = Simulation(2)
    for _ in range(50):
        sim.step((10, 100))
    for _ in range(220):
        sim.step((10, 1))
    require(sim.log.index(1, 50) == 257, "Expected rediscovery at request 258")
    require(sim.log[257:] == [1] * 13, "Failed to switch to improved dormant method")
    sim = Simulation(2)
    for _ in range(10):
        sim.step((10, 20))
    sim.step((1000000, 20))
    sim.step((10, 20))
    require(sim.portfolio.stats.slowdowns == 0, "Single outlier caused a rescan")


def adversarial():
    # Even one forced trial can cost arbitrarily more than the best fixed choice.
    sim = Simulation(2)
    for _ in range(2):
        sim.step((1, 999_999_999))
    require(sim.now == 10**9, "Cold-start example")
    # Metadata does not help if each context is evicted before it can learn.
    thrash = Simulation(2, max_keys=2)
    for i in range(90):
        thrash.step((30, 1), key=i % 3)
    stats = thrash.portfolio.stats
    require(stats.initial == 90 and stats.evictions == 88, "Eviction accounting")
    require(thrash.log == [0] * 90, "Restart order")
    # A different best method can be learned independently for each shape.
    split = Simulation(2)
    for i in range(40):
        split.step((100, 1) if i % 2 else (1, 100), key=i % 2)
    require(split.log[4:] == [0, 1] * 18, "Shape histories collided")
    return sim.now // 2


def fuzz(count):
    rng = Random(24917)
    n = 0
    for _ in range(count):
        k = rng.randrange(2, 9)
        low = rng.randrange(1, 13)
        sim = Simulation(k, min_gap=low, gap=low + 3, max_gap=low + 23)
        calls = rng.randrange(50, 300)
        histories, costs = Counter(), [0] * k
        for _ in range(calls):
            key = rng.randrange(3)
            durations = tuple(rng.choice([0, 1, 10, 60, 700, 2**80]) for _ in range(k))
            choice = sim.step(durations, key)
            costs[choice] += max(1, durations[choice])
            histories[key] += 1
        s = sim.portfolio.stats
        require(s.initial == sum(min(k, x) for x in histories.values()), "Cold count")
        require(s.challenges <= sum(max(0, x - k) // low for x in histories.values()),
                "Challenge count exceeded per-context bound")
        require(s.switches <= s.challenges, "Impossible number of switches")
        require(s.calls == tuple(sim.log.count(i) for i in range(k)), "Choice counts")
        require(s.elapsed_ns == tuple(costs), "Duration accounting")
        n += calls
    return n


def exceptions():
    calls = []

    def fail(request):
        calls.append("failed")
        raise LookupError("one failed invocation")

    def other(request):
        calls.append("other")

    p = Portfolio((fail, other))
    before = p.stats
    reject(LookupError, lambda: p.run(7))
    require(calls == ["failed"] and p.stats == before, "Failure retried or charged")
    recursive = Portfolio([lambda x: recursive.run(x), other])
    reject(RuntimeError, lambda: recursive.run(1))
    for options in (dict(min_gap=-1), dict(gap=3), dict(max_gap=10),
                    dict(max_keys=0), dict(min_gap=True), dict(gap=10.0)):
        reject(ValueError, lambda: Portfolio([fail, other], **options))
    reject(ValueError, lambda: Portfolio([other]))
    reject(ValueError, lambda: Portfolio([None, other]))
    reject(TypeError, lambda: p.run(0, key=[]))


def examples(count):
    rng = Random(99991)
    calls = 0
    for i in range(count):
        values = tuple(rng.randrange(-8, 9) for _ in range(rng.randrange(50)))
        queries = tuple(rng.randrange(-12, 18) for _ in range(rng.randrange(30)))
        k = rng.randrange(len(values) + 4)
        for fn in CASES["topk"].methods:
            require(fn((values, k)) == sorted(values)[:k], "Top-k mismatch")
        for fn in CASES["membership"].methods:
            want = tuple(any(x == y for y in values) for x in queries)
            require(fn((values, queries)) == want, "Membership mismatch")
        events, observations = sorted(values), sorted(queries)
        expected = [sum(x <= t for x in events) - 1 for t in observations]
        for fn in CASES["asof"].methods:
            require(fn((events, observations)) == expected, "As-of mismatch")
        pages = ("status=404 status=200 ", "", "status=0. ", "status=4045 ",
                 "status=α[ status=+++ ")
        labels = rng.choices((404, 200, 418, 45, "0.", "α[", "+++", 127), k=i % 9)
        request = (pages, *_patterns(labels))
        require(by_literals(request) == by_pattern(request), "Escaped literal mismatch")
        calls += 4
    for name, case in CASES.items():
        runner = Portfolio(case.methods)
        for i in range(40):
            row = case.make(rng, bool(i % 2))
            answer = runner.run(row, key=case.shape(row))
            require(answer == case.methods[0](row), f"{name} dispatch changed output")
            calls += 1
    return calls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    stationary()
    changes()
    exceptions()
    report = dict(ok=True, stable_requests=21000,
                  randomized_calls=fuzz(32 if args.quick else 320),
                  operation_checks=examples(100 if args.quick else 1200),
                  cold_start_ratio=adversarial())
    print(json.dumps(report) if args.json else report)


if __name__ == "__main__":
    main()
