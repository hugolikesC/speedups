"""Small differential examples for an online comparison policy."""

from bisect import bisect_left
from operator import eq, ge, gt, le, lt, ne
from random import Random

import policy

TOP = (1 << 63) - 1
HUGE = 1 << 220


class Plan(tuple):
    __slots__ = ()
    __hash__ = None

    def _deny(self, *args):
        raise AssertionError("reply inspected by the evaluator")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = _deny


def snapshot(reply):
    if type(reply) in (tuple, Plan):
        return type(reply), tuple(snapshot(x) for x in reply)
    return type(reply), reply


class Check:
    def __init__(self, label, solve):
        self.label = label
        self.solve = solve
        self.calls = calls = [0]
        self.saved = []
        self.seen = set()

        # Only this test harness counts entries. No decision reads the count.
        def measured(x):
            calls[0] += 1
            return solve(x)

        self.fn = policy.make(measured)

    def query(self, x):
        correct = snapshot(self.solve(x))
        actual = self.fn(x)
        if snapshot(actual) != correct:
            raise AssertionError((self.label, len(self.saved), x, correct, actual))
        self.saved.append((x, actual, correct))
        self.seen.add(x)

    def finish(self, report=True):
        del self.fn
        for x, actual, correct in self.saved:
            if snapshot(actual) != correct:
                raise AssertionError((self.label, "saved", x, correct, actual))
        if report:
            print(self.label, len(self.saved), "queries,", len(self.seen),
                  "distinct,", self.calls[0], "policy solve calls")
        return self.calls[0]


def run(label, solve, stream):
    test = Check(label, solve)
    for x in stream:
        test.query(x)
    return test.finish()


def operators():
    calls = queries = 0
    for op in (lt, le, gt, ge, eq, ne):
        for reflected in (False, True):
            for b in (-HUGE, -1, 0, 1, 19, TOP - 1, TOP, TOP + 1, HUGE):
                def decide(x):
                    return op(b, x) if reflected else op(x, b)

                points = sorted({x for x in (0, 1, b - 1, b, b + 1, TOP - 1, TOP)
                                 if 0 <= x <= TOP})
                for seq in (points, points[::-1]):
                    test = Check((op, reflected, b, seq), decide)
                    for x in seq:
                        test.query(x)
                        queries += 1
                    calls += test.finish(False)
    print("operator boundaries", queries, "queries,", calls, "policy solve calls")


# Packages available by a departure cutoff. The solver uses a small
# knapsack calculation to maximize value within the truck's capacity.
ORDERS = tuple((32 + (i % 8) * 60, 1 + i * 7 % 13, 1 + i * 19 % 31)
               for i in range(32))


def load_plan(x):
    best = [0] * 25
    ready = 0
    for release, weight, value in ORDERS:
        if release <= x:
            ready += 1
            for limit in range(24, weight - 1, -1):
                best[limit] = max(best[limit], best[limit - weight] + value)
    return Plan((ready, best[24], tuple(best[20:24]))) if ready else None


def tariff(x):
    if not -HUGE <= x < HUGE:
        return 99
    if x == 90 or 287 == x:
        return None
    if 123 != x and x != 124:
        pivot = 256 if x > 140 else 72
        if pivot >= x:
            return False if x < 16 else 0
        if x >= TOP - 1:
            return Plan((1, True))
        return Plan((pivot, False))
    return (True, 1) if x <= 123 else (1, True)


def mixed(x):
    if x < 512:
        return bisect_left(range(512), x) % 31
    return bisect_left(range(543, 768, 32), x)


def main():
    operators()
    run("unconditional None", lambda x: None, (TOP, 0, 1, 17, TOP - 1))
    rng = Random(1)
    truck = Check("load planning", load_plan)
    fee = Check("nested tariff", tariff)
    for x in rng.sample(range(512), 512) + [TOP, TOP - 1, 90, 123, 124, 287]:
        truck.query(x)
        fee.query(x)
    truck.finish()
    for _ in range(128):
        fee.query(rng.randrange(1 << 63))
    fee.finish()

    run("cheap scattered", mixed, rng.sample(range(512), 384))
    run("exact repeat only", mixed, list(range(96)) * 3)
    run("129-way churn", mixed, list(range(129)) * 3)
    run("fine then coarse", mixed, list(range(12)) + list(range(512, 768)))
    # The first wide probe absorbs three direct answers. No later
    # query hits that interval. New intervals need immediate admission.
    first = list(range(544, 768, 32))
    run("early evidence", mixed, list(range(12)) + [542, 513, 512, 541] +
        first + [v + 1 for v in first])
    periodic = list(range(120))
    blind = list(range(117))
    for j, gap in enumerate((15, 14, 15, 14)):
        start = 512 + 32 * j
        periodic.extend(range(start, start + 15))
        periodic.append(120 + j)
        # Every probe after the 117th miss lands on a singleton.
        blind.extend(range(start, start + gap))
        blind.append(117 + j)
    run("regular bursts", mixed, periodic)
    run("blind gaps", mixed, blind)
    # Exact direct entries can straddle the next probe on both sides.
    # Force removal at capacity, later evictions and fresh rediscovery.
    block = [542, 513, 512, 541, 530, 515, 543, 514, 512, 542]
    run("mixed turnover", mixed, list(range(128)) + block +
        rng.sample(range(768), 340) + block[::-1])
    print("All current and saved replies match direct calls, including types.")


if __name__ == "__main__":
    main()
