"""Wall time for rolling cost accounting, including maintenance.

All four variants use the same controller, replacing only the unit ledger.
The ordinary trace probes a small cost and one just beyond current capacity.
The heavy trace probes four costs requiring half to all live units to expire.
Admissions, completions, refund order and rolling expirations are identical
across the policies in a scenario. The injected clock never sleeps.
"""

from bisect import bisect_left
from collections import deque
from itertools import accumulate
from operator import attrgetter
from random import Random
from statistics import median
from time import perf_counter

if __package__:
    from .limits import Controller
else:
    from limits import Controller


class _Deque:
    def __init__(self):
        self.rows = deque()
        self.used = 0

    def append(self, row):
        self.rows.append(row)
        self.used += row.cost

    def expire(self, now):
        while self.rows and (self.rows[0].expires <= now or not self.rows[0].cost):
            self.used -= self.rows.popleft().cost

    def reconcile(self, row, actual):
        self.used -= row.cost - actual
        row.cost = actual

    def release_time(self, needed):
        for row in self.rows:
            needed -= row.cost
            if needed <= 0:
                return row.expires
        raise AssertionError("insufficient live charges")


class _Prefix:
    """Bisect cumulative costs. Lazily rebuild only the invalid suffix."""

    def __init__(self):
        self.rows = []
        self.sums = []
        self.base = self.head = self.used = 0

    def append(self, row):
        row.index = self.base + len(self.rows)
        self.rows.append(row)
        self.used += row.cost

    def expire(self, now):
        while self.head < len(self.rows):
            row = self.rows[self.head]
            if row.expires > now and row.cost:
                break
            self.used -= row.cost
            self.head += 1
        if self.head >= 64 and 2 * self.head >= len(self.rows):
            self.base += self.head
            del self.rows[:self.head]
            self.head = 0
            self.sums.clear()

    def reconcile(self, row, actual):
        self.used -= row.cost - actual
        row.cost = actual
        del self.sums[row.index - self.base:]

    def release_time(self, needed):
        if self.rows[self.head].cost >= needed:
            return self.rows[self.head].expires
        sums = self.sums
        if len(sums) < len(self.rows):
            costs = map(attrgetter("cost"), self.rows[len(sums):])
            tail = accumulate(costs, initial=sums[-1] if sums else 0)
            next(tail)
            sums.extend(tail)
        target = sums[-1] - self.used + needed
        return self.rows[bisect_left(sums, target, self.head)].expires


class _Blocks32:
    """Scan live totals of 32-row blocks, then the selected block."""

    def __init__(self):
        self.rows = []
        self.blocks = []
        self.base = self.head = self.used = 0

    def append(self, row):
        pos = len(self.rows)
        row.index = self.base + pos
        self.rows.append(row)
        if pos & 31:
            self.blocks[-1] += row.cost
        else:
            self.blocks.append(row.cost)
        self.used += row.cost

    def expire(self, now):
        rows = self.rows
        head = self.head
        while head < len(rows):
            row = rows[head]
            if row.expires > now and row.cost:
                break
            self.used -= row.cost
            self.blocks[head >> 5] -= row.cost
            head += 1
        if head >= 64 and 2 * head >= len(rows):
            cut = head & ~31
            self.base += cut
            del rows[:cut]
            del self.blocks[:cut >> 5]
            head -= cut
        self.head = head

    def reconcile(self, row, actual):
        refund = row.cost - actual
        self.used -= refund
        self.blocks[(row.index - self.base) >> 5] -= refund
        row.cost = actual

    def release_time(self, needed):
        rows = self.rows
        blocks = self.blocks
        head = self.head
        if rows[head].cost >= needed:
            return rows[head].expires
        for block in range(head >> 5, len(blocks)):
            if needed <= blocks[block]:
                break
            needed -= blocks[block]
        for i in range(max(head, block << 5), len(rows)):
            row = rows[i]
            needed -= row.cost
            if needed <= 0:
                return row.expires
        raise AssertionError("insufficient live block costs")


def _trace(seed, size, rounds, heavy):
    """Build an untimed reference by explicit integer-tick accounting."""
    rng = Random(seed)
    # A separate stream keeps the job sequence independent of probe counts.
    probe = Random(seed + 1)
    pending = []
    costs = []
    events, expected = [], []
    units = 8 * size
    depth = max(1, size // 2) if heavy else min(size, 16)
    used = refunds = 0

    def finish(index, now):
        nonlocal used, refunds
        old = costs[index]
        actual = rng.choice((old, old, 0, rng.randint(1, old - 1)))
        if index + size > now:
            used -= old - actual
            refunds += int(actual < old)
        costs[index] = actual
        events.append((now, "finish", index, actual))

    count = size + rounds
    for now in range(count):
        if now >= size:
            used -= costs[now - size]
        if len(pending) == depth:
            i = rng.randrange(depth)
            finish(pending[i], now)
            pending[i] = pending[-1]
            pending.pop()
        pending.append(now)
        cost = rng.randint(2, 8)
        costs.append(cost)
        used += cost
        events.append((now, "acquire", cost, None))
        if now < size:
            continue

        free = units - used
        if heavy:
            probes = [free + probe.randint((used + 1) // 2, used) for _ in range(4)]
        else:
            probes = [probe.randint(1, 8), free + probe.randint(1, min(8, used))]
        # For each future integer tick, one old charge leaves the window.
        # All probes see the same live costs and perform no actual admission.
        availability = list(accumulate(costs[-size:], initial=free))
        if availability[-1] != units:
            raise AssertionError("bad reference balance")
        for cost in probes:
            events.append((now, "delay", cost, None))
            expected.append(bisect_left(availability, cost))
    rng.shuffle(pending)
    for index in pending:
        finish(index, count - 1)
    expected.append(units - used)
    counts = {
        "admissions": count, "completions": count, "refunds": refunds,
        "queries": len(expected) - 1, "blocked": sum(x > 0 for x in expected[:-1]),
    }
    return events, expected, counts


def _replay(events, size, ledger):
    now = 0
    controller = Controller(units=8 * size, unit_window=size, initial=size + 1,
                            maximum=size + 1, adaptive=False, clock=lambda: now)
    if ledger is not None:
        controller._charges = ledger()
    tickets, observed = [], []
    for now, action, arg, value in events:
        if action == "acquire":
            ticket = controller.acquire(arg)
            if ticket is None:
                raise AssertionError("valid admission rejected")
            tickets.append(ticket)
        elif action == "finish":
            controller.finish(tickets[arg], actual=value)
        else:
            observed.append(controller.delay(arg))
    if controller.in_flight:
        raise AssertionError("unclosed operations")
    observed.append(controller.available_units())
    return observed


def run_lookup(seed=179, size=1024, rounds=256, repeats=3):
    """Time full traces from empty. Set rounds >= size for full turnover."""
    for value in (size, rounds, repeats):
        if type(value) is not int or value < 1:
            raise ValueError("size, rounds and repeats must be positive integers")
    methods = [("deque", _Deque), ("prefix", _Prefix), ("blocks32", _Blocks32),
               ("controller", None)]
    rows = []
    for scenario in ("ordinary", "heavy"):
        events, expected, counts = _trace(seed, size, rounds, scenario == "heavy")
        samples = {name: [] for name, _ in methods}
        for i in range(repeats):
            split = i % len(methods)
            for name, ledger in methods[split:] + methods[:split]:
                start = perf_counter()
                observed = _replay(events, size, ledger)
                elapsed = perf_counter() - start
                if observed != expected:
                    raise AssertionError(f"{scenario} {name} differs from reference")
                samples[name].append(elapsed)
        best = min(median(samples[name]) for name, ledger in methods if ledger is not None)
        for name, durations in samples.items():
            elapsed = median(durations)
            rows.append({
                "scenario": scenario, "policy": name, **counts,
                "seconds": elapsed, "seconds_samples": durations,
                "fastest_reference_ratio": best / elapsed if elapsed else None,
            })
    return {"seed": seed, "size": size, "rounds": rounds, "repeats": repeats,
            "time_basis": "wall", "results": rows}
