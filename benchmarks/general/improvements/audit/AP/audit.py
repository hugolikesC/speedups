"""Audit online rejection hints and isolate the cost of moving report fields."""

import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, rules, rows = job
    if kind == "notes":
        return tuple(all(row.find(word) < 0 for word in rules) for row in rows)
    if kind == "calendar":
        # No overlapping bits exactly when addition produces no carries.
        return tuple(all((a | b) == a + b for a, b in zip(rules, row)) for row in rows)
    if kind == "clip":
        return tuple(all(a * x <= c - b * y for a, b, c in rules) for x, y in rows)
    raise ValueError(kind)


def last_literal(job):
    """An independent text control retaining one rule and no position."""
    _, phrases, rows = job
    previous = None
    out = []
    for row in rows:
        if previous is not None and previous in row:
            out.append(False)
            continue
        for word in phrases:
            if word is not previous and word in row:
                previous = word
                out.append(False)
                break
        else:
            out.append(True)
    return tuple(out)


def exact(reply, wanted):
    return (type(reply) is tuple and len(reply) == len(wanted)
            and all(type(b) is bool for b in reply) and reply == wanted)


def validate(method, job, wanted):
    found = method(job)
    if not exact(found, wanted):
        kind, rules, rows = job
        for count in range(len(rows) + 1):
            prefix = kind, rules, rows[:count]
            actual = method(prefix)
            if not exact(actual, wanted[:count]):
                raise AssertionError((method.__name__, prefix, actual, wanted[:count]))
        raise AssertionError((method.__name__, job, found, wanted))
    return found


def encoded(stream):
    """Realize every combination of two independent failing predicates."""
    for kind, rules, options in (
        ("notes", ("cat", "car"), ("cab", "cat", "car", "cat car")),
        ("clip", ((1, 0, 0), (0, 1, 0)), ((0, 0), (1, 0), (0, 1), (1, 1))),
        ("calendar", (1, 4), ((2, 1), (3, 1), (2, 5), (3, 5))),
    ):
        yield kind, rules, tuple(options[index] for index in stream)


def small_jobs():
    for stream in product(range(4), repeat=6):
        yield from encoded(stream)

    # Force changes to a learned cycle, consecutive clean rows, then recovery.
    cycle = (1, 2, 1, 3, 0, 2)
    stream = cycle * 7 + cycle[1:] + cycle * 6 + (0,) * 25 + (2, 1, 3, 2) * 20
    for kind, rules, rows in encoded(stream):
        yield kind, rules, rows
        reverse = tuple(row[::-1] for row in rows) if kind == "calendar" else rows
        yield kind, rules[::-1], reverse
        yield kind, rules, rows[::-1]
        yield kind, rules, ()
        yield kind, (), ((),) * len(rows) if kind == "calendar" else rows

    large = 1 << 2048
    yield "calendar", (large,), ((large,), (large - 1,), (0,), (large + 1,))
    yield "calendar", (0, large, 1), ((large, 0, 0), (0, large, 0), (0, 0, 1)) * 12
    yield "clip", ((0, 0, 1), (0, 0, 0)), ((large, large), (-1, 0))
    yield "clip", ((0, 0, -1), (1, 2, -4)), ((0, 0), (1, -1), (-6, 0)) * 4
    yield "clip", ((1, -1, 0),), ((large, large), (large + 1, large))
    yield "clip", ((3, 4, 25), (-3, -4, 25)), ((3, 4), (3, 5), (-3, -4), (4, 3))
    yield "clip", ((large, 0, large ** 2), (0, -1, 2)), (
        (large, -2), (large + 1, -2), (0, -3), (0, 0),
    )
    reports = ("", "abc", "ab", "  ", "ab   c", "ab c", "ab c ab c", "abc ab c") * 6
    for phrases in (("",), ("a", "", "aa"), ("abc", "b", "ab", "abc"),
                    ("ab c", "ab   c", "  "), (" c", "ab c", "  b")):
        yield "notes", phrases, reports
        yield "notes", tuple(x.encode() for x in phrases), tuple(x.encode() for x in reports)


def tour(k):
    """Euler circuit through each ordered pair of distinct fields once."""
    edges = [[j for j in range(k) if i != j] for i in range(k)]
    path = [0]
    back = []
    while path:
        if edges[path[-1]]:
            path.append(edges[path[-1]].pop())
        else:
            back.append(path.pop())
    cycle = tuple(reversed(back))[:-1]
    pairs = set(zip(cycle, cycle[1:] + cycle[:1]))
    if len(cycle) != k * (k - 1) or len(pairs) != len(cycle) or cycle[0] != 0:
        raise AssertionError("invalid field tour")
    return cycle


def reports(n, k):
    # One warning per fixed-width status line. Every other field says DONE.
    rules = ("WARN",) + tuple(f"station {i} DONE" for i in range(1, n))
    lines = tuple("|".join("WARN" if i == j else "DONE" for j in range(k))
                  for i in range(k))
    varied = tour(k) * 2
    regular = tuple(range(k)) * (2 * (k - 1))
    if sorted(regular) != sorted(varied) or k * (k - 1) <= 2 * n + 6:
        raise AssertionError("bad control or tour length")
    return tuple(("notes", rules, tuple(lines[i] for i in order))
                 for order in (regular, varied))


def measure(method, job, wanted):
    # The ordinary built-in strings are tested separately. These wrappers count
    # calls into the real string operations without modifying either module.
    counts = dict(contains=0, rfind=0, endswith=0, slices=0)

    class Metered(str):
        def __contains__(self, word):
            counts["contains"] += 1
            return super().__contains__(word)

        def rfind(self, *args):
            counts["rfind"] += 1
            return super().rfind(*args)

        def endswith(self, *args):
            counts["endswith"] += 1
            return super().endswith(*args)

        def __getitem__(self, key):
            if isinstance(key, slice):
                counts["slices"] += 1
            return super().__getitem__(key)

    kind, rules, rows = job
    result = validate(method, (kind, rules, tuple(map(Metered, rows))), wanted)
    return counts, result


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py TRIAL_PATH IMPROVED_PATH")
    original = load("trial", sys.argv[1])
    candidate = load("improved", sys.argv[2])
    saved = []
    jobs = rows = controls = instrumented = 0

    def check(job):
        nonlocal jobs, rows, controls
        expected = reference(job)
        methods = original.direct, candidate.improved
        if job[0] == "notes":
            methods += (last_literal,)
            controls += 1
        for fn in methods:
            saved.append((fn.__name__, validate(fn, job, expected), expected))
        rows += len(expected)
        jobs += 1
        return expected

    for job in small_jobs():
        check(job)
    for n, k in ((16, 8), (64, 14), (256, 24)):
        for name, job in zip(("regular", "varied"), reports(n, k)):
            wanted = check(job)
            m = len(wanted)
            if any(wanted):
                raise AssertionError("a warning was missing")
            discovery = k + 2 if name == "regular" else m
            for method in (original.direct, candidate.improved, last_literal):
                counts, result = measure(method, job, wanted)
                saved.append((method.__name__, result, wanted))
                instrumented += 1
                if method is candidate.improved:
                    predicted = dict(contains=discovery, rfind=discovery,
                                     endswith=(n - 1) * discovery + m - discovery,
                                     slices=discovery)
                else:
                    predicted = dict(contains=m, rfind=0, endswith=0, slices=0)
                if counts != predicted:
                    raise AssertionError((name, n, method.__name__, counts, predicted))
                print(name, n, k, m, method.__name__, counts)

    for method, reply, wanted in saved:
        if not exact(reply, wanted):
            raise AssertionError(("retained reply changed", method, reply, wanted))
    print(f"PASS {jobs} jobs and {rows} rows per target, {controls} text controls, "
          f"{instrumented} instrumented runs, {len(saved)} saved replies.")


if __name__ == "__main__":
    main()
