"""Independent output and callback-count predictions for the two interfaces."""
from collections import Counter
from functools import partial

import bulk

METHODS = ("Direct", "Simple", "General", "Special", "Bulk", "Next", "FlatC", "Native")


def additions(kind, fn, native):
    if kind == "READ":
        return dict(Bulk=partial(bulk.grouped, fn),
                    Next=partial(bulk.grouped, fn, adaptive=True),
                    FlatC=partial(native.flat_read, fn), Native=partial(native.read, fn))
    return dict(Bulk=partial(bulk.reverse, fn), Next=partial(bulk.pending, fn),
                FlatC=partial(native.flat_find, fn), Native=partial(native.find, fn))


def read_counts(p, fn, rows, target):
    class Indexed(p.Indexed):
        def __init__(self, row):
            super().__init__(row)
            self.observed = {}

        def __getitem__(self, key):
            value = super().__getitem__(key)
            self.observed[key % len(self.row)] = value
            return value

    probes = [Indexed(row) for row in rows]
    values = tuple(map(fn, probes))
    p.need(p.stamp("READ", values, len(rows)) == target, "indexed answer")
    transcripts = [tuple(sorted(obj.observed.items())) for obj in probes]
    mask = set(probes[0].observed)
    keys = [tuple(row[j] for j in sorted(mask)) for row in rows]
    # Any signature either exits using only these fields or necessarily reads
    # some field outside the projection before it can distinguish group members.
    proved, exceptions = set(), 0
    for key, probe in zip(keys, probes):
        if probe.observed.keys() <= mask:
            proved.add(key)
        else:
            exceptions += 1
    n, distinct = len(rows), len(set(keys))
    grouped = len(proved) + exceptions
    python = n if len(set(keys[:32])) > 24 or distinct * 8 > n else grouped
    native = n if len(set(keys[:24])) > 18 or distinct * 3 > n else grouped
    return (dict(Direct=n, Simple=len(set(rows)), Bulk=grouped, Next=python,
                 FlatC=n, Native=native),
            dict(minimum=len(set(transcripts)), fields=len(mask), groups=distinct,
                 unproved_rows=exceptions))


def find_counts(rows, requests, expected, must_miss):
    n = len(rows)
    hits = {q: i for q, i in zip(requests, expected) if i >= 0}
    misses = len(set(requests)) - len(hits)
    last = max(hits.values(), default=-1) + 1
    prefix = n if misses else last
    direct = sum(n if i < 0 else i + 1 for i in expected)
    distinct = len(set(rows))
    minimum = len(set(rows[:prefix]))
    if must_miss:
        stop = last if misses == 1 else n
        upper = len(set(rows[:stop]))
        # A promised duplicate projected key may save one final query.
        lower = upper - int(misses >= 2 and distinct == n)
    else:
        stop = None
        upper = lower = min(minimum, distinct - 1)
    return (dict(Direct=direct, Simple=n, Bulk=n, Next=prefix, FlatC=n, Native=prefix),
            dict(minimum=minimum, distinct_requests=len(set(requests)), missing_keys=misses,
                 promised_stop=stop, conditional_lower=lower, conditional_upper=upper))


def prepare(p, kind, mod, factory, payload, must_miss, native=None):
    info = p.inputs(kind, payload)
    rows, requests = p.fresh(payload)
    if kind == "READ":
        fn = mod.compute
        expected = tuple(map(fn, rows))
        target = p.stamp(kind, expected, len(rows))
        calls, detail = read_counts(p, fn, rows, target)
    else:
        fn = mod.project
        keys = tuple(map(fn, rows))
        p.need(all(type(k) is int for k in keys) and len(set(keys)) < len(rows),
               "integer keys with a duplicate")
        first = {keys[i]: i for i in reversed(range(len(keys)))}
        expected = tuple(first.get(q, -1) for q in requests)
        p.need((-1 in expected) == must_miss, "wrong presence condition")
        target = p.stamp(kind, expected, len(requests))
        calls, detail = find_counts(rows, requests, expected, must_miss)

    count = 0

    def counted(row):
        nonlocal count
        count += 1
        return fn(row)

    if kind == "READ":
        audit = Counter()
        actual = tuple(map(factory(counted, audit), rows))
        p.need(count == audit["wide"] + audit["bypass"] + audit["stores"], "CL counts")
    else:
        actual = tuple(map(factory(rows, counted).find, requests))
        p.need(count <= 2 * len(rows), "CE counts")
    p.need(p.stamp(kind, actual, len(expected)) == target, "original general method")
    calls["General"] = count
    p.need(min(calls.values()) >= detail["minimum"], "callback floor violated")
    if native is not None:
        for name, solve in additions(kind, counted, native).items():
            count = 0
            answer = solve(*p.fresh(payload))
            p.need(p.stamp(kind, answer, len(expected)) == target and count == calls[name],
                   name + " instrumented answer or counts")
    return dict(info, output=p.digest(target), calls=calls, detail=detail), target
