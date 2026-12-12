"""Generated contract checks and an optional end-to-end CPU comparison."""
from argparse import ArgumentParser
from random import Random
from statistics import median
from time import process_time_ns

from candidate import run


class _Ticket:
    __slots__ = ("pos", "label", "bucket")

    def __init__(self, pos, label, collide):
        self.pos, self.label = pos, label
        self.bucket = 0 if collide else label

    def __hash__(self):
        return self.bucket

    def __eq__(self, other):
        if not isinstance(other, _Ticket):
            return NotImplemented
        return self.label == other.label and self.bucket == other.bucket


class _Projection:
    def __bool__(self):
        return False

    def __call__(self, row):
        return row[1]


def _answer(k):
    return None if k % 5 == 0 else (k % 7, k * k)


def _audit(labels, projected, collide):
    tickets = [_Ticket(i, x, collide) for i, x in enumerate(labels)]
    items = [[t.pos, t] for t in tickets] if projected else tickets.copy()
    original = items.copy()
    visited = []
    first = {}
    for i, x in enumerate(labels):
        first.setdefault(x, i)

    def evaluate(row):
        ticket = row[1] if projected else row
        i = ticket.pos
        if original[i] is not row or (visited and i <= visited[-1]):
            raise AssertionError("expected original items in increasing order")
        visited.append(i)
        return _answer(ticket.label)

    result, calls = run(evaluate, items, _Projection() if projected else None)
    if type(result) is not list or result != [_answer(x) for x in labels]:
        raise AssertionError("incorrect answers")
    if type(calls) is not int or calls != len(visited) or not set(first.values()) <= set(visited):
        raise AssertionError("call accounting or first occurrences")
    if len(items) != len(labels):
        raise AssertionError("input length changed")
    for i, row in enumerate(items):
        ticket = row[1] if projected else row
        if (row is not original[i] or ticket is not tickets[i] or ticket.pos != i
                or ticket.label != labels[i] or ticket.bucket != (0 if collide else labels[i])
                or projected and (len(row) != 2 or row[0] != i)):
            raise AssertionError("input changed")


def _exception(at, error, projected):
    rows = [0] * at + [1] + [2] * 384
    if projected:
        rows = [[i, x] for i, x in enumerate(rows)]
    touched = []

    def evaluate(row):
        x = row[1] if projected else row
        touched.append(x)
        if x == 1:
            raise error("boundary")
        return None

    def project(row):
        if row[0] > at:
            raise AssertionError("projection beyond failing callback")
        return row[1]

    try:
        run(evaluate, rows, project if projected else None)
    except (KeyError, StopIteration, RuntimeError) as exc:
        if type(exc) is not error and not (error is StopIteration and type(exc) is RuntimeError):
            raise
        if touched[-1:] != [1] or 2 in touched or touched.count(1) != 1:
            raise AssertionError("callback order")
    else:
        raise AssertionError("callback error swallowed")


def check():
    rng = Random(37229)
    tests = 0
    for n in (0, 1, 11, 12, 31, 64, 127, 128, 129, 383, 384, 1025, 4099):
        for labels in (list(range(n)), [0] * n, [i % 9 for i in range(n)],
                       [i if i < n // 3 else rng.randrange(17) for i in range(n)]):
            for projected in (False, True):
                for collide in (False, True):
                    _audit(labels, projected, collide)
                    tests += 1
    for i in (0, 1, 10, 24, 63, 128, 257, 512, 2047, 4097):
        for error in (KeyError, StopIteration):
            for projected in (False, True):
                _exception(i, error, projected)
                tests += 1
    if run(len, ["", "item", "item"])[0] != [0, 4, 4]:
        raise AssertionError("built-in callback")
    print(f"Passed {tests} ordered batches and exception checks plus a built-in callback.")


def _energy(row):
    known, readings = row
    return known if known is not None else sum(x * x for x in readings)


def _key(row):
    return row[0], tuple(row[1])


def _direct(fn, rows, key):
    return [fn(row) for row in rows], len(rows)


def _table(fn, rows, key):
    index = {}
    get, put = index.get, index.setdefault
    out = [v if (v := get((k := key(row)), index)) is not index
           else put(k, fn(row)) for row in rows]
    return out, len(index)


def _positions(fn, rows, key):
    # A single dictionary operation per item, including misses.
    index = {}
    put = index.setdefault
    out = []
    for i, row in enumerate(rows):
        source = put(key(row), i)
        out.append(fn(row) if source == i else out[source])
    return out, len(index)


def _traces(mode):
    rng = Random(9913)
    bank = [[rng.randrange(-32, 33) for _ in range(40)] for _ in range(4096)]
    templates = []
    for i, readings in enumerate(bank):
        known = None
        if mode == "known" or (mode in ("phases", "shuffled") and i < 2048):
            known = sum(x * x for x in readings)
        elif mode == "sparse":
            if i % 100 == 0:
                readings = bank[0]
        else:
            readings = bank[i % 17]
        templates.append((known, readings))
    if mode == "shuffled":
        rng.shuffle(templates)
    return lambda: [[v, xs.copy()] for v, xs in templates]


def benchmark():
    print("Median process CPU microseconds for 4,096 fresh records, five shuffled rounds")
    print("case           direct    by value  by position   selective   median fn calls")
    rng = Random(3167)
    for mode in ("known", "sparse", "repeated", "phases", "shuffled"):
        make = _traces(mode)
        expected = [_energy(row) for row in make()]
        distinct = len({_key(row) for row in make()})
        methods = [_direct, _table, _positions, run]
        times = {f: [] for f in methods}
        calls = []
        for _ in range(5):
            rng.shuffle(methods)
            for method in methods:
                rows = make()
                start = process_time_ns()
                answer, count = method(_energy, rows, _key)
                elapsed = process_time_ns() - start
                if answer != expected or type(count) is not int or not distinct <= count <= len(rows):
                    raise AssertionError(mode)
                if method in (_table, _positions) and count != distinct:
                    raise AssertionError("incomplete baseline")
                times[method].append(elapsed / 1000)
                if method is run:
                    calls.append(count)
                del answer, rows
        print(f"{mode:11} {median(times[_direct]):9.1f} {median(times[_table]):11.1f}"
              f" {median(times[_positions]):12.1f} {median(times[run]):11.1f} {median(calls):17d}")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    check()
    if args.bench:
        benchmark()
