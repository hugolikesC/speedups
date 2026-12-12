"""Conformance checks and a small comparison on generated inputs."""
from copy import deepcopy
from json import loads
from operator import itemgetter
from random import Random
from time import perf_counter_ns

from candidate import run


class Token:
    """Separate objects with deliberate collisions and no truth value."""
    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return isinstance(other, Token) and self.value == other.value

    def __bool__(self):
        raise AssertionError("tested a key for truth")


class Project:
    def __bool__(self):
        return False

    def __call__(self, row):
        return row["key"]


def verify(items, labels, key, slow):
    original = tuple(items)
    snapshot = deepcopy(items)
    values = (None, False, 0, b"", (), "", -0.0, (b"x", 1))
    expected = [values[k % len(values)] for k in labels]
    positions = {id(x): i for i, x in enumerate(items)}
    trace = []

    def worker(item):
        i = positions[id(item)]
        assert item is original[i]
        trace.append(i)
        if slow:
            sum(range(200))
        return expected[i]

    out, calls = run(worker, items, key)
    assert type(out) is list and out == expected
    assert all(type(x) is type(y) for x, y in zip(out, expected))
    assert type(calls) is int and calls == len(trace)
    assert trace == sorted(set(trace))
    first = {}
    for i, label in enumerate(labels):
        first.setdefault(label, i)
    assert set(first.values()) <= set(trace)
    assert items == snapshot and all(x is y for x, y in zip(items, original, strict=True))


def failure(n, cut, error, mode):
    calls, probes = [], []

    def visit(i):
        calls.append(i)
        if i == cut:
            raise error
        return i

    def key(row):
        probes.append(row[0])
        return row[0]

    class Fault:
        def __init__(self, i):
            self.i = i

        def __getitem__(self, index):
            return visit(self.i)

    def worker(row):
        sum(range(200))
        return visit(row[0])

    items = [(i,) for i in range(n)]
    if mode == "quick":
        items[cut:] = [Fault(i) for i in range(cut, n)]
        worker = itemgetter(0)
    try:
        run(worker, items, key if mode == "projected" else None)
    except Exception as caught:
        assert caught is error or (isinstance(error, StopIteration)
                                   and isinstance(caught, RuntimeError))
    else:
        raise AssertionError("callback failure did not propagate")
    assert calls == ([cut] if mode == "quick" else list(range(cut + 1)))
    assert all(i <= cut for i in probes)


def repeat_then_fail(projected):
    events = []

    def worker(item):
        k = item[0] if projected else item
        events.append(k)
        if k == 2:
            raise StopIteration("new key")
        sum(range(200))
        return None

    labels = [0, 1] * 600 + [2, 3]
    items = [[k] for k in labels] if projected else labels
    try:
        run(worker, items, itemgetter(0) if projected else None)
    except (StopIteration, RuntimeError):
        assert events[:2] == [0, 1] and events[-1] == 2 and 3 not in events
    else:
        raise AssertionError("skipped the first occurrence of a failing key")


def check():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    rng = Random(329)
    for n in (0, 1, 7, 8, 63, 127, 128, 129, 511, 512, 1024, 4097):
        labels = [rng.randrange(13) for _ in range(n)]
        verify([Token(k) for k in labels], labels, None, True)
        records = [{"key": Token(k) if k else None, "pos": i}
                   for i, k in enumerate(labels)]
        verify(records, labels, Project(), False)
    for reverse in (False, True):
        labels = list(range(550)) + [7, 99] * 900
        if reverse:
            labels.reverse()
        verify([[k, i] for i, k in enumerate(labels)], labels, itemgetter(0), True)

    repeat_then_fail(False)
    repeat_then_fail(True)

    # Equal original items need not have equal projected keys.
    items = [1, True, 1.0] * 500
    assert run(repr, items, str)[0] == list(map(repr, items))
    row = (2, 3)
    for get in (itemgetter(0), itemgetter(1), itemgetter(0)):
        out, calls = run(get, [row] * 200)
        assert out == [get(row)] * 200 and 1 <= calls <= 200
    for n, cuts in ((7, (0, 6)), (25, (1, 24)), (128, (7, 127)),
                    (513, (8, 9, 264, 265, 512)), (2049, (67, 561, 2048))):
        for cut in cuts:
            for error in (StopIteration, KeyError, TypeError):
                for mode in ("quick", "slow", "projected"):
                    failure(n, cut, error("stop"), mode)


def direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def always(fn, items, key):
    cache, out, missing = {}, [], object()
    get = cache.get
    if key is None:
        for x in items:
            value = get(x, missing)
            if value is missing:
                value = fn(x)
                cache[x] = value
            out.append(value)
    else:
        for x in items:
            k = key(x)
            value = get(k, missing)
            if value is missing:
                value = fn(x)
                cache[k] = value
            out.append(value)
    return out, len(cache)


def total(x):
    return x if type(x) is int else sum(loads(x))


def batches():
    indices = range(3072)

    def reading(i):
        return f"[{i},12,5,3,45,7]"

    def mixed(repeat_json):
        rows = []
        for i in indices:
            repeated = i % 2 == 1
            k = i % 7 if repeated else i + 10000
            rows.append([k, reading(k) if repeated == repeat_json else k + 72])
        return rows

    def amount(row):
        x = row[1]
        return x if type(x) is int else sum(loads(x))

    # The two batches have identical keys, order and answers.
    left, right = mixed(True), mixed(False)
    assert list(map(itemgetter(0), left)) == list(map(itemgetter(0), right))
    assert list(map(amount, left)) == list(map(amount, right))
    yield "repeat JSON", amount, lambda: mixed(True), itemgetter(0)
    yield "repeat ints", amount, lambda: mixed(False), itemgetter(0)
    yield "fresh JSON", total, lambda: [reading(i) for i in indices], None
    yield "rows", lambda r: total(r[0]), lambda: [[reading(i % 7), i] for i in indices], itemgetter(0)
    yield "lengths", len, lambda: [[i, 3, i % 9] for i in indices], tuple
    yield "shift", total, lambda: [i if i < 1024 else reading(i % 11) for i in indices], None


def bench():
    rng = Random(256)
    print("Median batch milliseconds / fn calls in that trial")
    print("case                   direct          always        selector")
    for name, fn, make, key in batches():
        ref, n = direct(fn, make(), key)
        distinct = always(fn, make(), key)[1]
        samples = {method: [] for method in (direct, always, run)}
        order = list(samples)
        for _ in range(7):
            rng.shuffle(order)
            for method in order:
                items = make()
                start = perf_counter_ns()
                out, calls = method(fn, items, key)
                elapsed = perf_counter_ns() - start
                assert out == ref and distinct <= calls <= n
                samples[method].append((elapsed, calls))
                del out
        print(f"{name:13}", end="")
        for rows in samples.values():
            elapsed, calls = sorted(rows)[len(rows) // 2]
            print(f" {elapsed/1e6:9.3f}/{calls:4d}", end="")
        print()


if __name__ == "__main__":
    check()
    print("Batch checks passed")
    bench()
