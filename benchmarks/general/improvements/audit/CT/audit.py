"""Differential tests and a component-based booking experiment."""

from bisect import bisect_right
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plans(kind, data):
    """Enumerate feasible plans literally on small instances."""
    if kind == "route":
        todo = [(len(data), 0, 0)]
        while todo:
            vertex, cost, legs = todo.pop()
            if vertex == 0:
                yield cost, legs
            else:
                for parent, weight in data[vertex - 1]:
                    todo.append((parent, cost + weight, legs + 1))
    elif kind == "cover":
        parents, costs = data
        for flags in product((0, 1), repeat=len(costs)):
            if all(flags[i] or flags[p] for i, p in enumerate(parents, 1)):
                yield sum(x for x, on in zip(costs, flags) if on), sum(flags)
    else:
        for flags in product((0, 1), repeat=len(data)):
            chosen = [job for job, on in zip(data, flags) if on]
            if all(b <= c or d <= a for i, (a, b, _) in enumerate(chosen)
                   for c, d, _ in chosen[:i]):
                yield -sum(r for _, _, r in chosen), len(chosen)


def long_bookings(data, fees):
    """Backward induction by start time, with a forward compatibility scan."""
    jobs = sorted(data)
    next_free = []
    for i, (_, end, _) in enumerate(jobs):
        j = i + 1
        while j < len(jobs) and jobs[j][0] < end:
            j += 1
        next_free.append(j)
    answers = []
    for x in fees:
        best = [(0, 0)] * (len(jobs) + 1)
        for i in range(len(jobs) - 1, -1, -1):
            cost, units = best[next_free[i]]
            best[i] = min(best[i + 1], (cost + x - jobs[i][2], units + 1))
        answers.append(best[0])
    return tuple(answers)


def reference(payload):
    kind, data, fees = payload
    if kind == "book" and len(data) > 8:
        return long_bookings(data, fees)
    options = list(plans(kind, data))
    return tuple(min((a + b * x, b) for a, b in options) for x in fees)


def components(jobs):
    """Yield consecutive blocks separated by a half-open cut."""
    if jobs:
        end = len(jobs)
        earliest = jobs[-1][0]
        for i in range(len(jobs) - 2, -1, -1):
            if jobs[i][1] <= earliest:
                yield jobs[i + 1:end]
                end = i + 1
            earliest = min(earliest, jobs[i][0])
        yield jobs[:end]


def local_lines(block):
    """Best reward for every attainable count, then integer winning ranges."""
    ends = []
    tables = [[0]]
    transitions = 0
    for start, end, reward in block:
        compatible = tables[bisect_right(ends, start)]
        best = tables[-1].copy()
        for count, value in enumerate(compatible, 1):
            candidate = value + reward
            if count == len(best):
                best.append(candidate)
            elif best[count] < candidate:
                best[count] = candidate
        transitions += len(compatible)
        ends.append(end)
        tables.append(best)

    # A lower count owns equality at the crossing. Delete empty ranges.
    lines = []
    for count in range(len(best) - 1, -1, -1):
        reward = best[count]
        while lines:
            first, previous, credit = lines[-1]
            switch = -((reward - credit) // (previous - count))
            if switch > first:
                break
            lines.pop()
        lines.append((switch if lines else 0, count, reward))
    return lines, transitions


def separated(data, fees):
    """Experimental alternative for workloads with small overlap components."""
    if not fees:
        return (), (0, 0, 0, 0)
    lo, hi = min(fees), max(fees)
    retained = [j for j in data if j[2] > lo]
    events = {0: (0, 0)}
    blocks = largest = transitions = 0
    for block in components(retained):
        blocks += 1
        largest = max(largest, len(block))
        lines, steps = local_lines(block)
        transitions += steps
        old_count = old_reward = 0
        for x, count, reward in lines:
            if x > hi:
                break
            a, b = events.get(x, (0, 0))
            events[x] = (a + count - old_count, b + reward - old_reward)
            old_count, old_reward = count, reward

    prices = sorted(events)
    active = []
    count = reward = 0
    for price in prices:
        dc, dr = events[price]
        count += dc
        reward += dr
        active.append((count, reward))
    replies = []
    for fee in fees:
        count, reward = active[bisect_right(prices, fee) - 1]
        replies.append((fee * count - reward, count))
    return tuple(replies), (blocks, largest, transitions, len(prices))


def small():
    fees = (6, 0, 2, 3, 5, 2, 4, 1)
    distant = (2**125, 2, 1, 0, 9, 2**125 - 1, 1, 3)
    # Every nonempty incoming row up to three vertices after the source.
    choices = []
    for n in range(4):
        if n:
            choices.append(tuple(tuple((i, w) for i, w in enumerate(costs) if w is not None)
                                 for costs in product((None, -1, 3), repeat=n)
                                 if any(w is not None for w in costs)))
        for graph in product(*choices):
            yield "route", graph, fees

    # Five feasible path lengths, independently chosen intercepts.
    prefix = tuple(((i, 0),) for i in range(4))
    for costs in product((-4, 0, 5, 12), repeat=5):
        yield "route", prefix + (tuple(enumerate(costs)),), distant

    for n in range(1, 5):
        for parents in product(*(range(i) for i in range(1, n))):
            for costs in product((-2, 0, 1, 4), repeat=n):
                yield "cover", (parents, costs), fees

    # Shared endpoints, ties in end time and late starts before prior groups.
    intervals = ((-1, 1), (0, 2), (1, 2), (1, 3), (2, 4))
    for weights in product((None, -1, 2, 5), repeat=len(intervals)):
        jobs = tuple((a, b, w) for (a, b), w in zip(intervals, weights) if w is not None)
        yield "book", jobs, fees
        yield "book", tuple(sorted(jobs, key=lambda j: (j[1], -j[0]))), distant


def boundaries():
    huge = 2**127 + 17
    for kind, data in (("route", ()), ("book", ()), ("cover", ((), (-huge,)))):
        for fees in ((), (0,), (huge,) * 7, (huge, 0, huge - 1, huge + 1)):
            yield kind, data, fees
    # The root-skipped line competes with simultaneous junction switches.
    yield "cover", ((0, 0, 1, 1, 2, 2), (0, 6, 6, 1, 1, 1, 1)), (5, 4, 3, 0, 4)
    yield "cover", ((0, 1, 2, 2, 3, 4), (0, -7, 2, 6, -3, 1, 0)), (9, 0, 6, 1, 2, 3)
    yield "route", (((0, -huge), (0, -huge)), ((1, 2), (0, 1))), (huge - 1, huge, 0)
    yield "book", ((-1, 1, 3), (-1, 1, 3), (1, 2, 3), (0, 2, 4)), (0, 2, 1, 2, 4)


def translated(payload):
    kind, data, fees = payload
    offset = 2**127 + 31
    if kind == "book":
        data = tuple((s, e, r + offset) for s, e, r in data)
    elif kind == "route":
        data = tuple(tuple((u, c - offset) for u, c in row) for row in data)
    else:
        parents, costs = data
        data = parents, tuple(c - offset for c in costs)
    return kind, data, tuple(x + offset for x in fees)


def appointments(m, mode):
    """Independent days with either one booking or two competing schedules."""
    jobs = []
    r = m + 1
    for k in range(1, m + 1):
        t = 4 * (k - 1)
        if mode == "single" or (mode == "last" and k != m):
            jobs.append((t, t + 4, k))
        else:
            jobs.extend(((t, t + 2, r), (t + 1, t + 3, 2 * r - k), (t + 2, t + 4, r)))
    if mode == "bridge":
        jobs.append((0, 4 * m + 1, 2 * r * m - 1))
    fees = tuple(range(m, -1, -1)) + (0, m // 2, m)
    return "book", tuple(jobs), fees


def support_count(candidate, payload, expected):
    """Replay only the inspected booking dispatch, without replacing any function."""
    _, jobs, fees = payload
    independent = candidate._independent(jobs, fees)
    if independent is not None:
        check("independent groups", payload, independent, expected)
        return 0, 0
    low, high = min(fees), max(fees)
    scale = len(jobs) ** 2 + 1
    links = candidate._links(jobs, scale, low)
    solve = candidate._schedule(links)
    charges = []

    def counted(h):
        charges.append(h)
        return solve(h)

    replay = candidate._support(counted, scale, fees, low, high)
    check("support replay", payload, replay, expected)
    return len(charges), len(charges) * len(links)


def check(name, payload, got, want):
    if (type(got) is not tuple or len(got) != len(want) or
            any(type(pair) is not tuple or len(pair) != 2 or
                any(type(x) is not int for x in pair) for pair in got) or got != want):
        raise AssertionError((name, payload, got, want))


def main():
    if len(argv) != 3:
        raise SystemExit("Supply the trial module followed by the improved module.")
    original = load("trial_review", argv[1])
    candidate = load("improved_review", argv[2])
    saved = []
    totals = {k: [0, 0] for k in ("route", "cover", "book")}

    def verify(payload):
        kind, data, fees = payload
        want = reference(payload)
        totals[kind][0] += 1
        totals[kind][1] += len(fees)
        for name, method in (("direct", original.direct), ("improved", candidate.improved)):
            got = method(payload)
            check(name, payload, got, want)
            saved.append((name, payload, got, want))
        stats = None
        if kind == "book":
            got, stats = separated(data, fees)
            check("components", payload, got, want)
            saved.append(("components", payload, got, want))
        return want, stats

    for payload in small():
        verify(payload)
    for payload in boundaries():
        standard, _ = verify(payload)
        shifted, _ = verify(translated(payload))
        check("translation", payload, shifted, standard)

    print("days mode jobs solves link-visits blocks max-block transitions event-prices")
    for m in (4, 16, 64):
        for mode in ("single", "last", "all", "bridge"):
            payload = appointments(m, mode)
            expected, stats = verify(payload)
            calls, visits = support_count(candidate, payload, expected)
            print(m, mode, len(payload[1]), calls, visits, *stats)
            if mode in ("all", "last"):
                assert calls == m + 1 and visits == len(payload[1]) * calls
                assert stats[2] == (4 * m if mode == "all" else m + 3)
            elif mode == "bridge":
                assert calls == 3 and stats[2] == 3 * m * m + m + 1

    for record in reversed(saved):
        check(*record)
    print("Cases and quotes per method", totals)
    print("PASS", len(saved), "retained tuples checked after subsequent calls")


if __name__ == "__main__":
    main()
