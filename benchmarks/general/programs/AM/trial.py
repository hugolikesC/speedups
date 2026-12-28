"""Online index admission for repeated queries on immutable versions."""

from itertools import accumulate
from random import Random


def _sum(data, start, stop):
    return sum(data[start:stop])


def _prefix(data):
    return list(accumulate(data, initial=0))


def _difference(table, start, stop):
    return table[stop] - table[start]


def _sum_quote(n, start, stop):
    return stop - start - 2, 3*n + 2


def _recent(data, start, code):
    return code in data[start:]


def _last(data):
    return dict(zip(data, range(len(data))))


def _seen(table, start, code):
    return table.get(code, -1) >= start


def _recent_quote(n, start, code):
    return n - start - 1, 3*n + 1


def _follow(data, vertex, steps):
    for _ in range(steps):
        vertex = data[vertex]
    return vertex


def _powers(data):
    return [data]


def _jump(table, vertex, steps):
    # Both indexed paths extend only to the largest power requested so far.
    while len(table) < steps.bit_length():
        row = table[-1]
        table.append([row[y] for y in row])
    while steps:
        bit = steps & -steps
        vertex = table[bit.bit_length() - 1][vertex]
        steps -= bit
    return vertex


def _walk_quote(n, vertex, steps):
    return steps - 2*steps.bit_count(), 28*n + 16


def _kernel(kind):
    if kind == "sum":
        return _sum, _prefix, _difference, _sum_quote
    if kind == "recent":
        return _recent, _last, _seen, _recent_quote
    if kind == "walk":
        return _follow, _powers, _jump, _walk_quote
    raise ValueError(kind)


def direct(payload):
    kind, versions, requests = payload
    scan = _kernel(kind)[0]
    return tuple(scan(versions[key], a, b) for key, a, b in requests)


def _on_reuse(versions, requests, scan, build, lookup, quote):
    # One direct query protects against one-off versions. Keep every reused index.
    tables = [None] * len(versions)
    answers = []
    for key, a, b in requests:
        table = tables[key]
        if table is None:
            tables[key] = False
            answers.append(scan(versions[key], a, b))
        else:
            if table is False:
                table = tables[key] = build(versions[key])
            answers.append(lookup(table, a, b))
    return tuple(answers)


def strong(payload):
    kind, versions, requests = payload
    return _on_reuse(versions, requests, *_kernel(kind))


def _admit(versions, requests, scan, build, lookup, quote):
    owner = candidate = table = None
    balance = 0
    answers = []
    for key, a, b in requests:
        data = versions[key]
        saving, price = quote(len(data), a, b)
        if saving <= 0:
            answers.append(scan(data, a, b))
            continue
        if key != owner:
            # Negative balance protects the resident. Positive backs one rival.
            if balance <= 0 or key == candidate:
                balance += saving
            elif saving <= balance:
                balance -= saving
                answers.append(scan(data, a, b))
                continue
            else:
                balance = saving - balance
            if balance < price:
                candidate = key
                answers.append(scan(data, a, b))
                continue
            table = None
            table = build(data)
            owner, balance = key, -price
        answers.append(lookup(table, a, b))
    return tuple(answers)


def optimized(payload):
    kind, versions, requests = payload
    return _admit(versions, requests, *_kernel(kind))


def label():
    return ("Energy totals over meter intervals",
            "Checking for recent event codes in logs",
            "Following workflow transitions on different plans",
            "Alternating interval queries on two meters")


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    def source(kind, n):
        if kind == "sum":
            return tuple(pick(400) - 100 for _ in range(n))
        if kind == "recent":
            return tuple(pick(4096) for _ in range(n))
        return tuple(pick(n) for _ in range(n))

    def request(kind, key, data, preview):
        n = len(data)
        if kind == "sum":
            if preview:
                start = pick(n - 48)
                return key, start, start + 4 + pick(45)
            return key, pick(n//4), n - pick(n//4)
        if kind == "recent":
            start = n - 4 - pick(45) if preview else pick(n//4)
            code = pick(4096) if pick(2) else data[start + pick(n - start)]
            return key, start, code
        steps = 1 + pick(40) if preview else 128 + pick(128)
        return key, pick(n), steps

    def mixed(kind, focus_size, preview_size):
        versions = [source(kind, focus_size + pick(focus_size//4)) for _ in range(2)]
        jobs = []
        for focus in (0, 1):
            for _ in range(5):
                for _ in range(20 + pick(9)):
                    jobs.append(request(kind, focus, versions[focus], False))
                key = len(versions)
                versions.append(source(kind, preview_size + pick(preview_size//2)))
                for _ in range(1 + pick(8)):
                    jobs.append(request(kind, key, versions[key], True))
        return kind, tuple(versions), tuple(jobs)

    def paired():
        n = 512 + pick(128)
        versions = source("sum", n), source("sum", n)
        jobs = []
        for _ in range(80):
            start, stop = pick(n//4), n - pick(n//4)
            jobs.extend(((0, start, stop), (1, start, stop)))
        return "sum", versions, tuple(jobs)

    return {"first": mixed("sum", 512, 1152),
            "second": mixed("recent", 896, 1280),
            "third": mixed("walk", 48, 256),
            "adverse": paired()}
