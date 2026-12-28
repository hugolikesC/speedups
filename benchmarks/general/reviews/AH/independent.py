"""Ordered splice replays. Optionally pass the reviewed experiment.py as argv[1]."""

from dataclasses import dataclass
from itertools import chain
from runpy import run_path
from sys import argv


@dataclass
class Counts:
    writes: int = 0
    shifts: int = 0
    probes: int = 0
    stores: int = 0
    peak: int = 0
    setup: int = 0


def window(data, queue, seed, step, w, even=False):
    """Keep only the changed interval mutable. Cache completions in the tail."""
    n = left = right = len(data)
    reads = 0
    for at, drop, put, read in queue:
        w.setup += 1
        if drop or put:
            left = min(left, at)
            right = min(right, n - at - drop)
            n += len(put) - drop
        reads += read
    right = min(right, len(data) - left)
    tail = len(data) - right
    middle = [data[i] for i in range(left, tail)]
    w.writes += len(middle)

    stride = right or 1
    if even and right:
        # Match the geometric strategy's maximum probes on this tail.
        span = budget = 0
        while span < right:
            span = 4 * span + 1
            budget += 1
            w.setup += 1
        stride = (right + budget - 1) // budget

    answers, memo, missing = [], {}, object()
    dirty = True
    prefix = seed
    if reads:
        for i in range(left):
            prefix = step(prefix, data[i])
    for at, drop, put, read in queue:
        if drop or put:
            a = at - left
            if drop != len(put):
                w.shifts += len(middle) - a - drop
            w.writes += len(put)
            middle[a:a + drop] = put
            dirty = True
        if not read:
            continue
        if dirty:
            state = prefix
            for item in middle:
                state = step(state, item)
            path = []
            for i in range(tail, len(data), stride):
                key = (i, state)
                w.probes += 1
                if (end := memo.get(key, missing)) is not missing:
                    state = end
                    break
                if len(answers) + 1 < reads:
                    path.append(key)
                for j in range(i, min(i + stride, len(data))):
                    state = step(state, data[j])
            for key in path:
                memo[key] = state
            w.stores += len(path)
            dirty = False
        answers.append(state)
    w.peak = len(memo)
    final = tuple(chain((data[i] for i in range(left)), middle,
                        (data[i] for i in range(tail, len(data)))))
    return tuple(answers), final


def spaced(data, queue, seed, step, w):
    return window(data, queue, seed, step, w, True)


def schedule(state, item):
    kind, value = item
    if kind == "start":
        return value
    lane, clock = state
    if kind == "release":
        return lane, max(clock, value)
    return lane, clock + value + lane


def proposals(length=341, count=24, gate=0, repeat=False, last=False):
    jobs = [("task", 1 + i % 3) for i in range(length)]
    if gate:
        jobs[gate - 1] = ("release", 3000)
    data = (("start", (0, 0)), *jobs)
    if last:
        data += (("task", 1),)
    queue = []
    for i in range(count):
        start = (i % 4, 0 if repeat else i)
        queue.append((0, 1, (("start", start),), not last))
        if last:
            queue.append((length + 1, 1, (("task", i + 1),), True))
    return data, tuple(queue), (0, 0), schedule


def lane_plan(data, queue):
    """Application control for endpoint replacements and four production lanes."""
    first, last = data[0], data[-1]
    minutes = tasks = releases = 0
    floor = [0] * 4
    for i in range(1, len(data) - 1):
        kind, value = data[i]
        if kind == "release":
            releases += 1
            for lane in range(4):
                bound = value - minutes - tasks * lane
                floor[lane] = max(floor[lane], bound)
        else:
            assert kind == "task"
            tasks += 1
            minutes += value
    replies = []
    for at, drop, put, read in queue:
        assert drop == len(put) == 1 and at in (0, len(data) - 1)
        if at == 0:
            first = put[0]
        else:
            last = put[0]
        if read:
            lane, start = first[1]
            end = minutes + tasks * lane + max(start, floor[lane])
            replies.append(schedule((lane, end), last))
    final = tuple(chain((first,), (data[i] for i in range(1, len(data) - 1)), (last,)))
    work = (len(data) - 2, 4 * releases, len(queue), len(replies), len(replies))
    return (tuple(replies), final), work


def oracle(data, queue, seed, step):
    replies = []
    for at, drop, put, read in queue:
        assert 0 <= at <= at + drop <= len(data)
        data = data[:at] + put + data[at + drop:]
        if read:
            state = seed
            for item in data:
                state = step(state, item)
            replies.append(state)
    return tuple(replies), data


def test(args, target, saved, label=""):
    data, queue, seed, step = args
    expected = oracle(*args)
    methods = [(window, Counts), (spaced, Counts)]
    if target:
        methods.extend((target[k], target["Work"]) for k in
                       ("direct", "aligned", "coalesced"))
    if label:
        plan = target["choose"](data, queue).__name__ if target else "-"
        print(label, "R,Q,F,distinct,plan", len(queue), len(expected[0]),
              len(expected[1]), len(set(expected[0])), plan)
    if step is schedule:
        result, costs = lane_plan(data, queue)
        assert result == expected
        if saved is not None:
            saved.append((result, expected))
        if label:
            print("lane_plan interior,bounds,edits,formulas,last_steps", *costs)

    def counted(state, item):
        nonlocal calls
        calls += 1
        return step(state, item)

    totals = {}
    for method, counter in methods:
        w, calls = counter(), 0
        result = method(data, queue, seed, counted, w)
        assert result == expected, (label, method.__name__)
        if counter is not Counts:
            assert calls == w.calls
        if saved is not None:
            saved.append((result, expected))
        row = (calls, getattr(w, "setup", 0), getattr(w, "scans", 0),
               getattr(w, "slots", 0), w.probes, w.stores, w.peak, w.writes,
               w.shifts, getattr(w, "comparisons", 0))
        totals[method.__name__] = row
        if label:
            print(method.__name__, *row)
    return totals


def main(target):
    saved = []
    print("method calls setup scans slots probes stores peak writes shifts equality")
    for label, opts in (("recurring", dict(repeat=True)), ("late", dict(gate=86)),
                        ("early", dict(gate=1)), ("never", {}),
                        ("both-ends", dict(repeat=True, last=True))):
        test(proposals(**opts), target, saved, label)

    # Exercise positional edits, duplicate reads, an empty version, a hidden
    # last edit, and a legitimate None suffix result.
    data = (7, 1, 2, 3, 8)
    edits = ((0, 0, (), True), (2, 1, (3, 4), False), (1, 1, (), True),
             (1, 2, (1,), True), (0, 0, (), True), (2, 0, (6,), False))
    trace = lambda s, x: s + (x,)
    for queue in ((), edits, edits + ((0, 5, (), True), (0, 0, (9,), False))):
        test((data, queue, (), trace), target, saved)
    test(((0, 1), ((0, 1, (0,), True),) * 5, None, lambda s, x: None),
         target, saved)

    runs = [test(proposals(96, 16, d), target, None) for d in range(1, 97)]
    print("96-position totals, maximum peak")
    for name in runs[0]:
        columns = zip(*(r[name] for r in runs))
        print(name, *(max(c) if j == 6 else sum(c) for j, c in enumerate(columns)))
    if target:
        delta = [r["spaced"][0] - r["coalesced"][0] for r in runs]
        print("spaced wins/ties/losses", sum(x < 0 for x in delta),
              delta.count(0), sum(x > 0 for x in delta))
    assert all(result == expected for result, expected in saved)
    print("Ordered replies, final sequences and retained outputs passed.")


if __name__ == "__main__":
    main(run_path(argv[1]) if len(argv) > 1 else None)
