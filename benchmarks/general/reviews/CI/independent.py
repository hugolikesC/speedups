"""Falsification test for ordered certificates on changing service schedules."""

from collections import deque
from heapq import heappop, heappush
from random import Random


def feasible(jobs):
    """Earliest possible completion in dispatch order, with release times."""
    finish = 0
    for release, duration, deadline in jobs:
        finish = max(release, finish) + duration
        if finish > deadline:
            return 0
    return 1


class Engine:
    """Count whether at least k current rows qualify, for each requested k.

    Rows are immutable. score(row) is a pure function returning integer 0 or 1.
    'direct' and 'eager' are controls. 'fifo', 'ordered' and 'probe' cache bounds.
    """

    def __init__(self, rows, mode, score=feasible):
        self.mode = mode
        self.score = score
        self.n = len(rows)
        self.low, self.high = 0, self.n
        self.rows = list(rows) if mode != "eager" else []
        self.values = []
        self.heap, self.stack, self.queue = [], [], deque()
        self.credit = 0
        self.calls = self.tests = self.reads = self.invalid = 0
        self.push = self.pop = self.scans = self.enqueued = self.drained = 0
        self.merges = self.extra = self.choices = self.peak = self.distinct = 0
        if mode == "eager":
            self.values = [score(row) for row in rows]
            self.low = sum(self.values)
            self.peak = self.n
        elif mode not in ("direct", "fifo", "ordered", "probe"):
            raise ValueError(mode)

    def _edit(self, edits):
        if self.mode == "eager":
            # Coalesce repeated replacements before doing any scoring.
            last = dict(edits)
            self.distinct += len(last)
            for i, row in last.items():
                value = self.score(row)
                self.calls += 1
                self.low += value - self.values[i]
                self.values[i] = value
            return
        if self.mode == "direct":
            for i, row in edits:
                self.rows[i] = row
            return
        size = len(self.values)
        dense = self.mode != "fifo" and 2 * len(edits) >= size
        before = self.invalid
        for i, row in edits:
            self.rows[i] = row
            if i >= size:
                continue
            self.reads += 1
            value = self.values[i]
            if value is None:
                continue
            self.low -= value
            self.high += 1 - value
            self.invalid += 1
            self.values[i] = None
            if self.mode == "fifo":
                self.queue.append(i)
                self.enqueued += 1
            elif not dense:
                heappush(self.heap, i)
                self.push += 1
        if dense and before != self.invalid:
            self.heap.clear()
            self.stack.clear()
            self.stack.extend(i for i in range(size-1, -1, -1) if self.values[i] is None)
            self.scans += size
            self.enqueued += len(self.stack)
        self._peak()

    def _peak(self):
        self.peak = max(self.peak, len(self.values) + len(self.queue)
                        + len(self.stack) + len(self.heap))

    def _first_hole(self):
        if self.heap and self.stack:
            self.merges += 1
        if self.heap and (not self.stack or self.heap[0] < self.stack[-1]):
            self.pop += 1
            return heappop(self.heap)
        self.drained += 1
        return self.stack.pop()

    def _answer(self, k):
        if self.mode == "eager":
            self.tests += 1
            return self.low >= k
        if self.mode == "direct":
            self.low, self.high, cursor = 0, self.n, 0
        spent = False
        while True:
            self.tests += 1
            if self.low >= k:
                return True
            self.tests += 1
            if self.high < k:
                return False
            if self.mode == "direct":
                i = cursor
                cursor += 1
            elif self.mode == "fifo":
                # Untouched suffix precedes queued invalidations. No initial queue.
                if len(self.values) < self.n:
                    i = len(self.values)
                else:
                    i = self.queue.popleft()
                    self.drained += 1
            else:
                holes = self.heap or self.stack
                probe = False
                if self.mode == "probe":
                    self.choices += 1
                    if holes and not spent and self.credit == 4 and len(self.values) < self.n:
                        self.credit = 0
                        self.extra += 1
                        spent = probe = True
                    elif self.credit < 4:
                        self.credit += 1
                i = self._first_hole() if holes and not probe else len(self.values)
            value = self.score(self.rows[i])
            self.calls += 1
            self.low += value
            self.high -= 1 - value
            if self.mode != "direct":
                if i == len(self.values):
                    self.values.append(value)
                    self._peak()
                else:
                    self.values[i] = value

    def apply(self, edits, thresholds):
        self._edit(edits)
        return tuple(self._answer(k) for k in thresholds)


class Meter:
    """Record exact job visits by wrapping the scorer's input iterator."""

    def __init__(self):
        self.jobs = 0

    def _visit(self, row):
        for job in row:
            self.jobs += 1
            yield job

    def score(self, row):
        return feasible(self._visit(row))


def schedule(rng, kind):
    # Loose, infeasible near the end, or unconditioned rolling deadlines.
    jobs = []
    bad = 16 + int(rng.random() * 8)
    finish = 0
    for j in range(24):
        start = 8*j + int(rng.random() * 5)
        duration = 3 + int(rng.random() * 11)
        finish = max(start, finish) + duration
        slack = int(rng.random() * 10)
        deadline = finish + slack if kind != "mixed" else start + 18 + slack
        if kind == "late" and j == bad:
            deadline = finish - 1
        jobs.append((start, duration, deadline))
    return tuple(jobs)


def streams(seed):
    for case in ("rolling", "standby", "only-first", "shift", "full"):
        rng = Random(seed)
        n = 128
        kind = "mixed" if case in ("rolling", "full") else "ok"
        rows = tuple(schedule(rng, "late" if case in ("only-first", "shift") and i else kind)
                     for i in range(n))
        frames = []
        for t in range(80):
            if case == "rolling":
                # A volatile group and occasional changes in the remaining fleet.
                indices = [int(rng.random() * (16 if j < 9 else n)) for j in range(12)]
                k = (8, 35, 56, 20)[(t // 5) % 4]
            elif case == "full":
                indices, k = range(n), 36
            elif case == "shift" and t == 20:
                # A relief shift becomes available after the first quarter.
                indices, k = range(n), 1
            else:
                indices, k = (0,), 1
            edits = tuple((i, schedule(rng, kind)) for i in indices) if t else ()
            frames.append((edits, (k,)))
        yield case, rows, frames


def reference(rows, frames, score):
    current = list(rows)
    replies = []
    for edits, thresholds in frames:
        for i, row in edits:
            current[i] = row
        total = sum(map(score, current))
        replies.append(tuple(total >= k for k in thresholds))
    return tuple(replies)


def _slack(jobs):
    # Independently track cumulative work and unavoidable idle time.
    work = idle = 0
    for release, duration, deadline in jobs:
        idle = max(idle, release - work)
        work += duration
        if deadline - work < idle:
            return 0
    return 1


def check(rows, frames, binary=False, report=False):
    expected = reference(rows, frames, int if binary else _slack)
    versions = len(rows) + sum(len(dict(edits)) for edits, _ in frames)
    for mode in ("direct", "eager", "fifo", "ordered", "probe"):
        meter = Meter()
        engine = Engine(rows, mode, int if binary else meter.score)
        prep = len(rows) if mode == "eager" else 0
        initial_jobs = meter.jobs
        saved, costs = [], []
        for (edits, thresholds), want in zip(frames, expected):
            before = engine.calls
            result = engine.apply(edits, thresholds)
            if type(result) is not tuple or any(type(v) is not bool for v in result) or result != want:
                raise AssertionError((mode, len(saved), result, want))
            costs.append(engine.calls - before)
            saved.append(result)
        if mode == "direct":
            direct = costs
        elif prep + engine.calls > versions:
            raise AssertionError("rescored a row version")
        if mode in ("ordered", "probe"):
            for cost, normal, (_, ks) in zip(costs, direct, frames):
                if cost > normal + (len(ks) if mode == "probe" else 0):
                    raise AssertionError("per-frame bound")
            if engine.calls - engine.extra > sum(direct) or 5*engine.extra > engine.calls:
                raise AssertionError("credit bound")
        if report:
            print(mode, prep, engine.calls, max(costs), initial_jobs, meter.jobs-initial_jobs,
                  engine.tests, engine.reads, engine.invalid, engine.push, engine.pop,
                  engine.scans, engine.enqueued, engine.drained, engine.merges, engine.peak,
                  engine.choices, engine.extra)
        del engine
        if tuple(saved) != expected:
            raise AssertionError("saved reply changed")


def main():
    from itertools import product
    choices = ((), ((1, 0),), ((0, 1), (0, 0)), ((2, 0), (1, 1)))
    calls = tuple(product(choices, ((), (0, 2, 1, 2, 4), (3, -1, 1))))
    for rows in product((0, 1), repeat=3):
        for frames in product(calls, repeat=2):
            check(rows, frames, binary=True)
    print("ordered tiny histories", 8 * len(calls)**2)
    print("mode prep calls max-per-frame prep-jobs jobs tests reads invalid push pop"
          " scan queued drained merges peak choices probes")
    for seed in (37, 91):
        for name, rows, frames in streams(seed):
            print(name, seed, "writes", sum(len(e) for e, _ in frames),
                  "distinct", sum(len(dict(e)) for e, _ in frames),
                  "true", sum(sum(a) for a in reference(rows, frames, feasible)))
            check(rows, frames, report=True)


if __name__ == "__main__":
    main()
