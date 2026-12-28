"""Exact conjunctions for changing inputs. Optional argument: directory of Gates."""

from collections import Counter, OrderedDict
from itertools import product
from random import Random
import sys


class Engine:
    def __init__(self, rows, sources, rules):
        self.rows = rows
        self.values = list(sources)
        self.tests = tuple(f for _, f in rules)
        self.out = bytearray(len(rows))
        self.work = Counter()
        self.result = None

    def mark(self, i, passed):
        if self.out[i] != passed:
            self.out[i] = passed
            self.work["flips"] += 1

    def freeze(self, before):
        if self.result is None or self.work["flips"] != before:
            self.result = bytes(self.out)
            self.work["copies"] += len(self.out)
        return self.result


class Direct:
    def __init__(self, rows, sources, rules):
        self.rows = rows
        self.values = list(sources)
        self.tests = tuple(f for _, f in rules)
        self.work = Counter()
        self.scan()

    def scan(self):
        self.work["rows"] += len(self.rows)
        self.work["copies"] += len(self.rows)
        self.result = bytes(all(f(row, self.values) for f in self.tests) for row in self.rows)
        return self.result

    def change(self, key, value):
        self.values[key] = value
        return self.scan()


class Masks(Engine):
    """Cache successful checks lazily, with one known-false bit per rejected row."""

    def __init__(self, rows, sources, rules):
        super().__init__(rows, sources, rules)
        self.all = (1 << len(rules)) - 1
        self.touched = [0] * len(sources)
        for j, (deps, _) in enumerate(rules):
            for key in deps:
                self.touched[key] |= 1 << j
                self.work["edges"] += 1
        self.good = [0] * len(rows)
        self.bad = [0] * len(rows)
        self.refresh(self.all)

    def refresh(self, changed):
        before = self.work["flips"]
        keep = self.all ^ changed
        self.work["rows"] += len(self.rows)
        for i, row in enumerate(self.rows):
            passed = self.good[i] & keep
            if self.bad[i] & keep:
                self.good[i] = passed
                self.work["skipped"] += 1
                continue
            remaining = self.all ^ passed
            while remaining:
                bit = remaining & -remaining
                if not self.tests[bit.bit_length() - 1](row, self.values):
                    self.bad[i] = bit
                    break
                passed |= bit
                remaining ^= bit
                self.work["added"] += 1
            else:
                self.bad[i] = 0
            self.good[i] = passed
            self.mark(i, not remaining)
        return self.freeze(before)

    def change(self, key, value):
        self.values[key] = value
        mask = self.touched[key]
        return self.refresh(mask) if mask else self.result


class Since(Engine):
    """One last complete pass per row and one recency list for all checks."""

    def __init__(self, rows, sources, rules, guarded=False):
        super().__init__(rows, sources, rules)
        self.guarded = guarded
        self.changed = [[] for _ in sources]
        for j, (deps, _) in enumerate(rules):
            for key in deps:
                self.changed[key].append(j)
                self.work["edges"] += 1
        self.tick = 0
        self.last = [-1] * len(rows)
        self.recent = OrderedDict.fromkeys(range(len(rules)), 0)
        self.groups = [[] for _ in range(len(rules) + 1)]
        self.visit(range(len(rows)))
        self.freeze(0)

    def visit(self, indices, first=None, witness=None):
        w = self.work
        w["groups"] += 1
        w["rows"] += len(indices)
        for i in indices:
            failed = len(self.tests)
            for j, touched in self.recent.items():
                w["dates"] += 1
                if touched <= self.last[i]:
                    break
                if j == witness:
                    w["skips"] += 1
                    continue
                if not self.tests[j](self.rows[i], self.values):
                    failed = j
                    break
                # An invalidated witness was touched this edit. Probe it
                # only after the first declared affected check has passed.
                if j == first and witness is not None:
                    w["guesses"] += 1
                    if not self.tests[witness](self.rows[i], self.values):
                        w["hits"] += 1
                        failed = witness
                        break
            success = failed == len(self.tests)
            if success:
                self.last[i] = self.tick
                w["stamps"] += 1
            self.groups[failed].append(i)
            w["writes"] += 1
            self.mark(i, success)

    def change(self, key, value):
        self.values[key] = value
        affected = self.changed[key]
        if not affected:
            return self.result
        self.tick += 1
        # Most recent first, preserving declaration order within an edit.
        for j in reversed(affected):
            self.recent[j] = self.tick
            self.recent.move_to_end(j, last=False)
        self.work["moves"] += len(affected)
        self.work["slots"] += len(affected) + 1
        waiting = []
        for j in (*affected, len(self.tests)):
            if self.groups[j]:
                waiting.append((j, self.groups[j]))
                self.groups[j] = []
        before = self.work["flips"]
        for old, group in waiting:
            # A probe in second position can only help if it moves up.
            jump = (self.guarded and len(affected) >= 3
                    and affected[2] <= old < len(self.tests))
            self.visit(group, affected[0], old if jump else None)
        return self.freeze(before)


def schedule(mode, n=192, width=48):
    # A line has a peak rating and one free-capacity figure per time slot.
    rng = Random(1)

    def capacities(low, size):
        return tuple(low + int(rng.random() * 8) for _ in range(size))

    def slot(j, key):
        return (key,), lambda row, s: (row[1][j] >= s[key], 1)

    if mode == "overlap":
        rows = [(12, capacities(2, width)) for _ in range(n)]
        rules = [slot(j, j) for j in range(width)]
        edits = []
        for a in range(0, width, 4):
            b = (a + 1) % width
            edits.extend(((a, 8), (b, 7), (a, 0), (b, 0)))
        return rows, (0,) * width, rules, edits

    if mode == "late":
        rows = [(12, capacities(12, width - 1) + (8 if i % 16 == 0 else 4,))
                for i in range(n)]
        rules = [slot(j, 0) for j in range(width)]
        return rows, (8,), rules, [(0, v) for v in (9, 8) * 6]

    def whole_shift(row, s):
        for k, available in enumerate(row[1], 1):
            if available < s[0]:
                return False, k
        return True, len(row[1])

    rows = [(5 + i % 3, capacities(12, width - 1) + (1,)) if i % 16 else
            (9, capacities(12, width)) for i in range(n)]
    rules = [((0,), lambda row, s: (row[0] >= s[0], 1)), ((0,), whole_shift)]
    return rows, (2,), rules, [(0, v) for v in (10, 8) * 6]


def observer(f, cost):
    def test(row, sources):
        answer, cells = f(row, sources)
        cost["calls"] += 1
        cost["cells"] += cells
        return answer
    return test


def counters(engine, cost):
    raw = engine.work
    report = raw.copy() if isinstance(raw, Counter) else Counter(vars(raw))
    if "calls" in report:
        assert report["calls"] == cost["calls"]
    for k in ("cells", "calls"):
        report[k] = cost[k]
    return report


def compare(problem, methods, verbose=False):
    rows, sources, rules, edits = problem
    expected = []
    if verbose:
        print("shape", len(rows), len(sources), len(rules),
              sum(len(deps) for deps, _ in rules), len(edits))
    for name, factory in methods:
        cost = Counter()
        wrapped = [(deps, observer(test, cost)) for deps, test in rules]
        engine = factory(rows, sources, wrapped)
        init = counters(engine, cost)
        replies = [engine.result]
        for key, value in edits:
            replies.append(engine.change(key, value))
            assert replies[-1] == engine.result
        delta = counters(engine, cost) - init
        del engine
        assert all(type(r) is bytes and len(r) == len(rows) for r in replies)
        if not expected:
            expected = replies
        else:
            assert replies == expected, name
        if verbose:
            print(name, "setup", dict(+init), "edits", dict(delta))


def checks(methods):
    rows = tuple(product(range(2), repeat=3))
    rules = [((0,), lambda r, s: (r[0] == s[0], 1)),
             ((1,), lambda r, s: (r[1] != s[1], 1)),
             ((0, 2), lambda r, s: (r[2] == (s[0] ^ s[2]), 1)),
             ((0, 1, 2), lambda r, s: (r[1] != (s[0] ^ s[1] ^ s[2]), 1)),
             ((), lambda r, s: (r[0] <= r[2], 1))]
    edits = tuple(product(range(3), range(2)))
    for path in product(edits, repeat=4):
        compare((rows, (0, 0, 0), rules, path), methods)
    compare(((), (0, 0, 0), rules, edits), methods)
    compare((rows, (0, 0, 0), (), edits), methods)
    compare((rows, (0, 0, 0), rules[:1], edits), methods)


def main():
    methods = [("Direct", Direct), ("Masks", Masks), ("Since", Since),
               ("Guarded", lambda *args: Since(*args, guarded=True))]
    if len(sys.argv) == 2:
        sys.path.insert(0, sys.argv[1])
        from experiment import Gates
        methods.extend([("Fixed", lambda *args: Gates(*args, policy="fixed")),
                        ("Learn", Gates)])
    for mode in ("overlap", "late", "guard"):
        print(mode)
        compare(schedule(mode), methods, True)
    checks(methods)
    print("ok")


if __name__ == "__main__":
    main()
