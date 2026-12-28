"""Independent checks for ordered lookups and a transcript deadline experiment."""

from collections import Counter
from decimal import Decimal
from fractions import Fraction
import importlib.util
from itertools import product
import sys


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(payload):
    kind, rows, queries = payload
    out = []
    if kind == "dependencies":
        # Overwrite from the back so each name maps to the first declaration.
        first = {rows[i][0]: i for i in reversed(range(len(rows)))}
        level = queries
        seen = set()
        while level:
            children = []
            for name in level:
                if name in seen:
                    continue
                seen.add(name)
                i = first.get(name, -1)
                out.append((name, i))
                if i != -1:
                    children.extend(rows[i][1])
            level = children

    elif kind == "picking":
        # Revisit the entire stock ledger in expiry order for every order.
        stock = [quantity for _, quantity in rows]
        for sku, demand in queries:
            picks = []
            for i, (key, _) in enumerate(rows):
                if not demand:
                    break
                if sku == key and stock[i]:
                    units = min(stock[i], demand)
                    stock[i] -= units
                    demand -= units
                    picks.append((i, units))
            out.append((tuple(picks), demand))

    elif kind == "transcript":
        # Read one query at a time with a matched-prefix length.
        for start, words in queries:
            times = []
            for word, stamp in rows[start:]:
                if len(times) == len(words):
                    break
                if word == words[len(times)]:
                    times.append(stamp)
            out.append(tuple(times) if len(times) == len(words) else ())
    else:
        raise ValueError(kind)
    return tuple(out)


def exact_deadlines(rows, queries):
    """Try one removable expiry event per active search. Return answers and counts."""
    n = len(rows)
    starts = {}
    out = [()] * len(queries)
    for slot, (start, words) in enumerate(queries):
        if words and start + len(words) <= n:
            starts.setdefault(start, []).append(slot)

    limits = sorted(starts) + [n]
    waiting = {}
    due = {}
    times = {}
    reads = advances = registrations = expired = 0
    for j, start in enumerate(limits[:-1]):
        for slot in starts[start]:
            words = queries[slot][1]
            times[slot] = []
            waiting.setdefault(words[0], set()).add(slot)
            due.setdefault(n - len(words), set()).add(slot)
            registrations += 1

        for i in range(start, limits[j + 1]):
            reads += 1
            word, stamp = rows[i]
            # A match on the final permissible row is still valid.
            for slot in waiting.pop(word, ()):
                advances += 1
                words = queries[slot][1]
                partial = times[slot]
                last = n - len(words) + len(partial)
                due[last].remove(slot)
                if not due[last]:
                    del due[last]
                partial.append(stamp)
                if len(partial) == len(words):
                    out[slot] = tuple(times.pop(slot))
                else:
                    waiting.setdefault(words[len(partial)], set()).add(slot)
                    due.setdefault(last + 1, set()).add(slot)
                    registrations += 1

            for slot in due.pop(i, ()):
                expired += 1
                key = queries[slot][1][len(times.pop(slot))]
                waiting[key].remove(slot)
                if not waiting[key]:
                    del waiting[key]
            if not waiting:
                break

    if times or due or waiting:
        raise AssertionError("a deadline survived the final row")
    return tuple(out), (reads, advances, registrations, expired)


def identical(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(identical(x, y) for x, y in zip(a, b))
    return a == b


def require_equal(method, payload, expected, actual):
    if not identical(expected, actual):
        print("MISMATCH", method)
        print("payload", repr(payload))
        print("reference", repr(expected))
        print("actual", repr(actual))
        raise AssertionError(method)


def sequences(items, maximum):
    for length in range(maximum + 1):
        yield from product(items, repeat=length)


def cases():
    keys = (0, "0")
    declarations = tuple(product(keys, ((), (0,), ("0", 0), ("?", "0"))))
    for rows in sequences(declarations, 3):
        for roots in ((0,), ("0", 0), ("?", 0, "0", "?")):
            yield "dependencies", rows, roots
    yield "dependencies", (("x", ("x",)),), ()
    yield "dependencies", (
        ("later", ("root",)), ("root", ("later", "", -1)),
        ("root", ("shadow",)), (-1, ("", 0))
    ), ("missing", "root", -1, "root")

    lots = tuple(product(keys, (1, 2)))
    orders = tuple(product(keys, (1, 3))) + (("absent", 2),)
    for rows in sequences(lots, 2):
        for queries in sequences(orders, 3):
            yield "picking", rows, queries
    for number in (float, Fraction, Decimal):
        half = number(1) / 2
        rows = ((0, 1), ("0", half), (0, half), (0, number(3)))
        orders = ((0, number(1)), (0, number(2)), ("0", 1), (0, 4), (0, half))
        yield "picking", rows, orders
        yield "picking", rows[::-1], orders[::-1]
    yield "picking", ((-1, 10**60), ("x", 1)), ((-1, 1),) * 60 + ((-1, 10**60),)

    patterns = tuple(sequences(keys, 4))
    for names in sequences(keys, 4):
        rows = tuple((key, i + 0.5 if i % 2 else i) for i, key in enumerate(names))
        all_queries = tuple(product(range(len(rows) + 2), patterns))
        yield "transcript", rows, all_queries
        yield "transcript", rows, all_queries[::-1]
        # Simultaneous and late starts, strict deadlines, repeated words,
        # empty searches and late failure after a partial match.
        probes = ((0, (0, 0)), (0, ("0", 0, "0")), (1, ("0",)),
                  (2, (0, "0")), (2**80, (0,)), (0, ()), (0, (0, "absent")))
        for queries in product(probes, repeat=2):
            yield "transcript", rows, queries

    rows = tuple(("x", i) for i in range(64))
    yield "transcript", rows, ()
    yield "transcript", rows, ((0, ("x",) * 64), (1, ("x",) * 64),
                               (63, ("x",)), (64, ("x",)), (65, ()))
    yield "transcript", rows, ((0, ("missing",) * 64), (55, ("x",) * 9))


def interference(n, slack, count, extra):
    # Every long search misses all its legal positions for the first word.
    # The remaining common suffix is one word too short even with perfect hits.
    rows = tuple(("ready" if i <= slack else "x", i) for i in range(n))
    prefix = ("x",) * (n - slack - 1)
    queries = tuple((0, prefix + (i,)) for i in range(count))
    if extra:
        queries += ((0, ("ready",)),)
    return "transcript", rows, queries


def main():
    if len(sys.argv) != 3:
        raise SystemExit("usage: audit.py trial.py improved.py")
    original = load("original", sys.argv[1])
    candidate = load("candidate", sys.argv[2])
    saved = []
    counts = Counter()

    def check(payload):
        kind, rows, queries = payload
        expected = reference(payload)
        methods = [("direct", original.direct), ("improved", candidate.improved)]
        replies = []
        for name, fn in methods:
            try:
                answer = fn(payload)
            except Exception:
                print("EXCEPTION", name, repr(payload))
                raise
            require_equal(name, payload, expected, answer)
            replies.append((name, answer))
        work = None
        if kind == "transcript":
            answer, work = exact_deadlines(rows, queries)
            require_equal("deadlines", payload, expected, answer)
            replies.append(("deadlines", answer))
        saved.append((payload, expected, replies))
        counts[kind] += 1
        return work

    for payload in cases():
        check(payload)

    print("n slack searches extra | derived shared-bound reads advances | "
          "deadline reads advances registrations expiries")
    for n, slack, count in ((2, 0, 1), (17, 0, 6), (32, 4, 12), (128, 7, 40)):
        for extra in (0, 1):
            payload = interference(n, slack, count, extra)
            work = check(payload)
            if work != (slack + 1, extra, count + extra, count):
                raise AssertionError((payload, work))
            # Loop counts derived for this family, without instrumenting either input module.
            reads = n if extra else slack + 1
            advances = (1 + count * (n - slack - 1)) if extra else 0
            print(n, slack, count, extra, "|", reads, advances, "|", *work)

    for payload, expected, replies in saved:
        for name, actual in replies:
            require_equal("retained " + name, payload, expected, actual)
    print("PASS", dict(counts), "total", sum(counts.values()),
          "retained replies", sum(len(group) for _, _, group in saved))


if __name__ == "__main__":
    main()
