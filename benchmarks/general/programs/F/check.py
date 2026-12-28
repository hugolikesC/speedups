"""Independent, deterministic checks for trial.py. Run with python3 -B -bb check.py."""

from itertools import chain, islice, product
from random import Random

import trial


def require(test, reason):
    if not test:
        raise AssertionError(reason)


def portable(x, depth=0):
    if depth > 12:
        return False
    if type(x) is tuple:
        return all(portable(y, depth + 1) for y in x)
    if type(x) is int:
        return x.bit_length() <= 256
    return (x is None or type(x) in (bytes, bool) or
            (type(x) is str and x.isascii()))


def fragments(i, line):
    buf = bytearray()
    for c in line:
        if c == 9:
            buf.extend(b" " * (4 - len(buf) % 4))
        else:
            buf.append(c)
    return [(i, j // 64, bytes(buf[j:j + 64])) for j in range(0, len(buf) or 1, 64)]


def reference(job):
    """Materialize candidates before selecting an answer."""
    kind, initial, events = job
    rows, answers = list(initial), []
    if kind == "wrap":
        parts = [fragments(i, line) for i, line in enumerate(rows)]
    for event in events:
        if type(event) is tuple:
            i, replacement = event
            rows[i] = replacement
            if kind == "wrap":
                parts[i] = fragments(i, replacement)
            continue

        if kind == "wrap":
            answer = next(islice(chain.from_iterable(parts), event - 1, None), None)
        elif kind == "stock":
            balance = 0
            states = []
            for i, (stamp, increase, decrease) in enumerate(rows):
                balance += increase
                balance -= decrease
                states.append((i, stamp, balance))
            answer = next((r for r in states if r[2] >= event), None)
        else:
            fits = [(i, name, capacity - (used + event))
                    for i, (name, capacity, used) in enumerate(rows)
                    if used + event <= capacity]
            answer = fits[0] if fits else None
        answers.append(answer)
    return tuple(answers)


def equal(got, want):
    # Exact plain types, including the distinction between booleans and integers.
    if type(got) is not type(want):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(equal(a, b) for a, b in zip(got, want))
    return got == want


def verify(job, expected=None):
    if expected is None:
        expected = reference(job)
    saved = [fn(job) for fn in (trial.optimized, trial.strong, trial.direct)]
    for reply in saved:
        require(equal(reply, expected), (job[0], expected[:5], reply[:5]))
    return expected


def counted(job, method, expected):
    """Observe measurement calls without changing either lookup algorithm."""
    original = trial._spec
    measure, *settings = original(job[0])
    calls = 0

    def observe(row):
        nonlocal calls
        calls += 1
        return measure(row)

    try:
        trial._spec = lambda kind: (observe, *settings)
        require(equal(method(job), expected), "measurement changed result")
    finally:
        trial._spec = original
    return calls


def generated():
    labels = trial.label()
    require(type(labels) is tuple and len(labels) == len(set(labels)) == 4, labels)
    require(all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels), labels)
    old = {}
    for seed in (1, 2):
        jobs = trial.cases(seed)
        require(type(jobs) is dict and tuple(jobs) == ("first", "second", "third", "adverse"),
                "case keys")
        for name, job in jobs.items():
            require(portable(job) and len(repr(job)) < 1 << 20, name)
            answers = verify(job)
            require(portable(answers) and len(repr(answers)) < 1 << 20, "answer shape")
            require(job != old.get(name), "unchanged case")
            old[name] = job
            n = len(job[1])
            edits = sum(type(c) is tuple for c in job[2])
            visits = sum(n if result is None else result[0] + 1 for result in answers)
            block = counted(job, trial.strong, answers)
            progressive = counted(job, trial.optimized, answers)
            require(progressive <= block == n + edits, "row measurement bound")
            print(seed, name, "direct visits", visits, "block measurements", block,
                  "progressive measurements", progressive)
        require(jobs == trial.cases(seed), "input changed")


def edges():
    for kind in ("wrap", "stock", "host"):
        verify((kind, (), ()))
        verify((kind, (), (1, 1, 2)))
    lines = (b"", b"a" * 63 + b"\tb", b"y" * 64, b"z" * 65, b"\t\t")
    verify(("wrap", lines, (1, 3, (1, b"\t" * 17), 2, 3, 6, 10, (0, b"n" * 129),
                            9, 2, 1, (2, b""), 20, 7)))
    # Equal scores can hide changed labels, times and bytes.
    verify(("wrap", (b"A", b"B"), (1, (0, b"C"), 1, 2)))
    verify(("stock", ((1, 5, 4),), (1, (0, (2, 8, 7)), 1, 2)))
    verify(("host", (("a", 9, 5),), (4, (0, ("b", 10, 6)), 4, 5)))
    # Hidden candidates become records, are overtaken, then become visible again.
    rows = tuple((str(i), n, 0) for i, n in enumerate((5, 4, 4, 7, 8, 12, 9, 3)))
    verify(("host", rows, (7, (0, ("x", 2, 0)), 3, 5, (1, ("y", 10, 0)),
                           8, 12, (1, ("z", 1, 0)), 7, 2, 8, 13)))
    # Force a partial-page fallback with cached values, unseen edits and a pending hit.
    stock = tuple((i, 1, 0) for i in range(67))
    verify(("stock", stock, (41, (0, (0, 0, 2)), (58, (58, 9, 0)), 62, 65, 100, 1)))
    # The troublesome case for increasing record lists is repeated inner insertion.
    hosts = tuple((str(i), i * 2, 0) for i in range(66))
    verify(("host", hosts, (126, (2, ("tie", 2, 0)), 4, (2, ("new", 7, 0)), 6, 130)))


def exhaustive():
    count = 0
    for kind in ("stock", "host"):
        def row(index, x):
            return (index, x, 2) if kind == "stock" else (str(index), 5, 5 - x)

        for values in product((0, 2, 5), repeat=3):
            rows = tuple(row(i, x) for i, x in enumerate(values))
            for i, new in product(range(3), (0, 2, 5)):
                commands = (1, 3, (i, row(i, new)), 0, 1, 5, 6, 10, 3, 2, 0)
                verify((kind, rows, commands))
                count += 1
    return count


def mixed():
    for seed in (1, 2):
        rng = Random(seed)
        for kind in ("stock", "host", "wrap"):
            def fresh(i):
                if kind == "stock":
                    return i, rng.randrange(17), rng.randrange(14)
                if kind == "host":
                    return str(i), 24, rng.randrange(25)
                return rng.choice((b"a", b"\t", b"td")) * rng.randrange(97)

            for n in (1, 7, 31, 32, 33, 65, 129):
                rows = tuple(fresh(i) for i in range(n))
                events = []
                for _ in range(38):
                    i = rng.randrange(n)
                    events.append((i, fresh(i)) if rng.randrange(5) < 2 else rng.randrange(1, 32))
                for stop in (0, 1, 9, len(events)):
                    job = kind, rows, tuple(events[:stop])
                    expected = verify(job)
                    edits = sum(type(e) is tuple for e in job[2])
                    require(counted(job, trial.optimized, expected) <= n + edits, "fallback bound")


if __name__ == "__main__":
    generated()
    edges()
    print("exhaustive traces", exhaustive())
    mixed()
    print("ok")
