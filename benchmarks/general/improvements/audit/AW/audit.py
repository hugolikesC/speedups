"""Independent oracles and an exact replacement bound for pack searches."""

from fractions import Fraction
from heapq import heappop, heappush
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, permutations, product
from math import gcd
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pack_oracle(row):
    """Explore purchases in bill order until a delivery covers the order."""
    need, menu = row
    heap = [(0, 0)]
    seen = set()
    while heap:
        bill, delivered = heappop(heap)
        if delivered >= need:
            return bill
        if delivered in seen:
            continue
        seen.add(delivered)
        for units, price in menu:
            heappush(heap, (bill + price, delivered + units))
    raise AssertionError("Unreachable order")


def path_oracle(grid):
    """Enumerate every choice of the steps that go down."""
    height, width = len(grid), len(grid[0])
    steps = range(height + width - 2)
    best = None
    for down in combinations(steps, height - 1):
        i = j = 0
        cost = grid[0][0]
        for step in steps:
            if step in down:
                i += 1
            else:
                j += 1
            cost += grid[i][j]
        if best is None or cost < best:
            best = cost
    return best


def wrap_oracle(row):
    width, text = row
    used = 0
    lines = 1
    for word in text.split(" "):
        space = int(used != 0)
        if used + space + len(word) > width:
            lines += 1
            used = len(word)
        else:
            used += space + len(word)
    return lines


def bounded_packs(row):
    """Return the exact cost and number of positive copy counts tested.

    A packet of s/gcd(s,u) copies of a size-u offer can be replaced
    with base packs. Keep separate layers when combining the offers.
    """
    need, menu = row
    s, p = min(menu, key=lambda a: (Fraction(a[1], a[0]), a[0]))
    best = ((need + s - 1) // s) * p
    states = {need: 0}
    trials = 0
    for u, c in menu:
        period = s // gcd(s, u)
        if period == 1:
            continue
        updated = states.copy()
        for remaining, paid in states.items():
            for _ in range(1, period):
                trials += 1
                remaining -= u
                paid += c
                if paid >= best:
                    break
                if remaining <= 0:
                    best = paid
                    break
                best = min(best, paid + ((remaining + s - 1) // s) * p)
                if paid < updated.get(remaining, best):
                    updated[remaining] = paid
        states = updated
    return best, trials


def check_reply(label, job, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, job, "outer shape", actual, expected))
    for i, (got, want) in enumerate(zip(actual, expected)):
        if (type(got) is not tuple or any(type(x) is not int for x in got)
                or got != want):
            raise AssertionError((label, job, "request index", i, got, want))


class Audit:
    def __init__(self, trial, candidate):
        self.methods = (trial.direct, candidate.improved)
        self.saved = []
        self.jobs = self.rows = self.requests = self.pack_checks = 0

    def verify(self, job, retain=False):
        kind, rows, queries = job
        oracle = {"packs": pack_oracle, "roads": path_oracle, "text": wrap_oracle}[kind]
        costs = tuple(oracle(row) for row in rows)
        if kind == "packs":
            for row, cost in zip(rows, costs):
                tested, _ = bounded_packs(row)
                if tested != cost:
                    raise AssertionError(("replacement bound", row, tested, cost))
                self.pack_checks += 1
        expected = tuple(tuple(i for i, cost in enumerate(costs)
                               if cost <= cap)[:quota] for cap, quota in queries)
        for fn in self.methods:
            reply = fn(job)
            check_reply(fn.__name__, job, reply, expected)
            if retain:
                self.saved.append((fn.__name__, job, reply, expected))
        self.jobs += 1
        self.rows += len(rows)
        self.requests += len(queries)
        return expected

    def finish(self):
        for name, job, reply, expected in self.saved:
            check_reply(name + " retained", job, reply, expected)
        print("PASS", self.jobs, "jobs", self.rows, "rows", self.requests,
              "requests", self.pack_checks, "pack cost checks",
              len(self.saved), "saved replies")


def stress(audit):
    # The useful large offer leaves two units uncovered. A long run of
    # six-unit purchases is exactly exchangeable for four-unit purchases.
    for t in (1, 4, 16, 64, 256):
        n = 12 * t + 3
        for price, premium in ((1, 0), (4 * t + 1, 1)):
            menu = ((4, 4 * price), (6, 6 * price + premium),
                    (n - 2, (n - 2) * price + 2 * premium))
            row = n, menu
            cap = n * price + 2 * t * premium
            exact = (n + 1) * price
            queries = ((cap, 1), (exact, 1), (n * price - 1, 1),
                       (exact, 0), (cap, 1))
            expected = audit.verify(("packs", (row,), queries), retain=True)
            cost, trials = bounded_packs(row)
            if cost != exact or trials != 4 or expected != ((), (0,), (), (), ()):
                raise AssertionError(("stress invariant", row, cost, trials, expected))
            rows = tuple((n, order) for order in permutations(menu))
            audit.verify(("packs", rows, ((cap, 6), (exact, 6), (exact, 3))))
        # The first count follows from the loop bound proved in README.
        print("Demand", n, "derived target copy trials", 4 * t + 3,
              "checked bounded trials per price variant", trials)

    # A one-size purchase can instead be exact. It should not matter
    # which offer is seen first or how large the currency unit is.
    n = 195
    menu = ((4, 4), (6, 6), (n, n))
    queries = ((n - 1, 9), (n, 9), (n, 2), (n + 1, 1))
    baseline = None
    for factor in (1, 10**60 + 7):
        rows = tuple((n, tuple((u, p * factor) for u, p in order))
                     for order in permutations(menu))
        job = "packs", rows, tuple((cap * factor, k) for cap, k in queries)
        reply = audit.verify(job)
        if baseline is not None and baseline != reply:
            raise AssertionError(("currency rescaling", job, reply, baseline))
        baseline = reply


def menus(audit):
    # All ordered triples, including duplicates and tied unit prices.
    options = tuple(product(range(2, 5), range(1, 4)))
    queries = tuple((cap, 10) for cap in range(16)) + ((3, 0), (5, 1), (3, 2))
    for menu in product(options, repeat=3):
        rows = tuple((n, menu) for n in range(1, 10))
        audit.verify(("packs", rows, queries))
    # Exercise the two-offer shortcut, plus an offer that dwarfs demand.
    for menu in product(options, repeat=2):
        rows = tuple((n, menu) for n in range(9, 0, -1))
        audit.verify(("packs", rows, queries[::-1]))
    huge = 10**65
    rows = ((9, ((huge, 2), (4, 1))), (9, ((3, huge), (4, huge + 1))),
            (1, ((huge, huge),)), (20, ((1, 3), (7, 21))))
    audit.verify(("packs", rows, ((-1, huge), (1, 1), (2, 5), (huge, huge),
                                  (3 * huge, 4), (huge, 0))), retain=True)


def admission(audit):
    # Make every rank sequence and every small quota vector explicit.
    for costs in product((1, 2, 3), repeat=4):
        rows = tuple((1, ((1, c),)) for c in costs)
        for q1, q2, q3 in product((0, 1, 2, 5), repeat=3):
            queries = ((2, q2), (1, q1), (3, q3), (2, q2 // 2), (1, 0))
            audit.verify(("packs", rows, queries))
    # Interleaved bin ranks with a single large quota force the linked
    # reconstruction path. Keep cap one unfilled until the final row.
    costs = tuple(2 + 7 * i % 19 for i in range(38)) + (1,)
    rows = tuple((1, ((1, c),)) for c in costs)
    queries = tuple((cap, 2) for cap in range(1, 20)) + ((20, 39), (20, 3))
    answer = audit.verify(("packs", rows, queries), retain=True)
    reverse = audit.verify(("packs", rows, queries[::-1]))
    if answer != reverse[::-1]:
        raise AssertionError("Request order changed the admission frontier")


def other_costs(audit):
    for height, width in ((1, 1), (1, 4), (4, 1), (2, 2), (2, 3), (3, 2), (3, 3)):
        rows = tuple(tuple(cells[i:i + width]
                           for i in range(0, len(cells), width))
                     for cells in product((1, 7), repeat=height * width))
        queries = tuple((cap, len(rows)) for cap in range(36)) + ((5, 1), (7, 0))
        audit.verify(("roads", rows, queries))
    trap = ((1, 1, 20), (2, 12, 1), (1, 1, 1))
    audit.verify(("roads", (trap, ((1,),), ((10**70,),)),
                  ((6, 2), (1, 1), (5, 1), (10**70, 4))), retain=True)
    for width in (12, 13, 22, 40):
        rows = tuple((width, " ".join("w" * x for x in lengths))
                     for lengths in product((1, 6, 11, 12), repeat=5))
        queries = tuple((cap, len(rows) + 1) for cap in range(1, 6)) + ((2, 7),)
        audit.verify(("text", rows, queries))
    row = 12, " ".join(["x" * 12] * 17)
    audit.verify(("text", (row, (12, "a"), (10**60, row[1])),
                  ((16, 3), (17, 3), (1, 2), (0, 0))), retain=True)
    for kind, row in (("text", row), ("packs", (1, ((1, 1),))), ("roads", trap)):
        audit.verify((kind, (), ((1, 1), (2, 0))))
        audit.verify((kind, (row,), ()))
        audit.verify((kind, (row,), ((1, 0), (-3, 7), (0, 1))))


def main(paths):
    if len(paths) != 2:
        raise SystemExit("Supply trial.py followed by improved.py")
    trial = load("trial", paths[0])
    candidate = load("candidate", paths[1])
    audit = Audit(trial, candidate)
    stress(audit)
    menus(audit)
    admission(audit)
    other_costs(audit)
    audit.finish()


if __name__ == "__main__":
    main(sys.argv[1:])
