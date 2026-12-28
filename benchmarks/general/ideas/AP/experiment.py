"""Exact conjunctions with one budgeted, transition-predicted probe."""

from collections import Counter
from random import Random


def _stop(test, row, lo, hi):
    for i in range(lo, hi):
        if not test(row, i):
            return i
    return hi


def direct(test, row, n):
    return _stop(test, row, 0, n) == n


class GuardedAll:
    """Call once per row. Only the Boolean conjunction is observable."""

    def __init__(self, test, n, guard=3, budget=64):
        if n < 0 or guard < 0 or budget < 1:
            raise ValueError("invalid size, guard or budget")
        self.test, self.n = test, n
        self.guard, self.budget = min(guard, n), budget
        self.credit = 0
        self.previous = n  # n also represents a successful conjunction
        self.follow = [0] * (n + 1)

    def __call__(self, row):
        test, n, g = self.test, self.n, self.guard
        if _stop(test, row, 0, g) < g:
            return False
        if g == n:
            return True

        state = self.previous
        p = self.follow[state]
        credit = self.credit
        if credit == self.budget and g < p < n:
            if not test(row, p):
                # The observed blocker matches an already confirmed edge.
                self.previous = p
                return False
            w = _stop(test, row, g, p)
            if w < p:
                credit = 0  # Precisely one call beyond direct order.
            else:
                w = _stop(test, row, p + 1, n)
        else:
            w = _stop(test, row, g, n)

        # Direct cost is known here. Never infer it from a probe hit.
        if credit < self.budget:
            self.credit = min(self.budget, credit + min(w + 1, n))
        if p != w:
            # -w is tentative, +w confirmed. Slot zero never needs promoting.
            self.follow[state] = w if p == -w else -w
        self.previous = w
        return w == n


class LastFirst:
    """Comparison policy that always tries the previous blocker first."""

    def __init__(self, test, n):
        self.test, self.n, self.previous = test, n, n

    def __call__(self, row):
        p, n, test = self.previous, self.n, self.test
        if 0 < p < n:
            if not test(row, p):
                return False
            w = _stop(test, row, 0, p)
            if w == p:
                w = _stop(test, row, p + 1, n)
        else:
            w = _stop(test, row, 0, n)
        self.previous = w
        return w == n


def compare(test, n, phases, guard=3, budget=64):
    """Keep both learners live across phases. Instrument outside the policies."""
    trace = []

    def observed(row, i):
        trace.append(i)
        return test(row, i)

    last = LastFirst(observed, n)
    plan = GuardedAll(observed, n, guard, budget)
    g = plan.guard
    paid = spent = 0
    for name, rows in phases:
        c = Counter()
        for row in rows:
            trace.clear()
            expected = direct(observed, row, n)
            d = len(trace)
            trace.clear()
            prev = last.previous
            answer = last(row)
            ell = len(trace)
            assert answer is expected and len(set(trace)) == ell <= n
            last_probe = 0 < prev < n
            last_hit = last_probe and ell == 1
            c["last_writes"] += not last_hit
            c["last_scans"] += int(not last_hit) + int(
                last_probe and not last_hit and ell == d)
            trace.clear()
            state, credit = plan.previous, plan.credit
            edge = plan.follow[state]
            answer = plan(row)
            a = len(trace)
            assert answer is expected and len(set(trace)) == a <= n
            assert a <= d + 1 and (a <= d or d > g)
            paid += d
            spent += max(0, a - d)
            assert spent * budget + plan.credit <= paid

            c["rows"] += 1
            c["yes"] += expected
            c["direct"] += d
            c["last"] += ell
            c["plan"] += a
            c["better"] += a < d
            c["worse"] += a > d
            c["scans"] += 1  # guard
            if d > g:
                probe = trace[g] != g
                hit = probe and a == g + 1 and not answer
                c["probes"] += probe
                c["hits"] += hit
                c["reads"] += 1
                c["writes"] += edge != plan.follow[state]
                c["refills"] += credit < budget or a > d
                c["scans"] += int(not hit) + int(probe and not hit and a == d)
        yield name, c


def _examples():
    n = 64
    rng = Random(1)

    # Each out-of-range field blocks the record. Valid values vary independently.
    def records(blockers):
        for bad in blockers:
            yield tuple(100 if i in bad else int(100 * rng.random()) for i in range(n))

    def unrelated():
        for _ in range(1024):
            pos = int((n + 8) * rng.random())
            yield (pos,) if pos < n else ()

    yield from compare(lambda x, i: x[i] < 100, n, [
        ("records-run", records([(60,)] * 128)),
        ("records-shuffle", records(unrelated())),
        ("records-cycle", records([(55,), (62,), (47,)] * 64)),
    ])

    # Membership in the intersection of n half-planes tangent to a parabola.
    def inside(point, i):
        x, y = point
        return y >= 2 * i * x - i * i

    points = ((x, x * x - depth) for _ in range(32) for x in (41, 58)
              for depth in (1, 2, 6, 10, 0))
    yield from compare(inside, n, [("clipping", points)])

    # Keep descriptions with none of the excluded tags.
    tags = tuple(f"[tag-{i}]" for i in range(n))
    texts = (f"entry {j} " + (tags[50 + j % 2] if j % 9 else "")
             for j in range(288))
    yield from compare(lambda s, i: tags[i] not in s, n, [("text", texts)])

    # Synthetic adversaries with failures at the listed zero-based positions.
    def ok(bad, i):
        return i not in bad

    yield from compare(ok, n, [
        ("train", [(63,)] * 3),
        ("hidden-early", [(3, 63)] * 128),
        ("all-pass", [()] * 128),
        ("front", [(0,)] * 128),
    ])
    pattern = [(3,)] * 7 + [(4,), (3,)] * 4
    yield from compare(ok, n, [("budget-edge", pattern * 64)])


def main():
    fields = ("rows yes direct last plan better worse probes hits reads "
              "writes refills scans last_writes last_scans").split()
    print("case", *fields)
    for name, counts in _examples():
        print(name, *(counts[key] for key in fields))


if __name__ == "__main__":
    main()
