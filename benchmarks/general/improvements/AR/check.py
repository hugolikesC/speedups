"""Differential checks for the two reviewed implementations and this candidate."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import _match, _splice, improved


def load(name, source):
    spec = spec_from_file_location(name, source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(a, b):
    if type(a) is not type(b):
        return False
    if type(a) is tuple:
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def compare(label, job, trial, methods, expected=None):
    result = trial.direct(job)
    if expected is not None and not same(result, expected):
        raise AssertionError((label, "worked example", expected, result))
    saved = []
    for method in methods:
        actual = method(job)
        if not same(actual, result):
            raise AssertionError((label, method.__name__, job, result, actual))
        saved.append(actual)
    return result, saved


def record(op, i, rev=0):
    if op == "orders":
        return f"{i} {i + 1} {300 + rev} 5000\n".encode()
    if op == "geometry":
        return f"{i} {i} -2 -90 {100 + rev} 11 -3\n".encode()
    return f"{i} Alley map MAP revision{rev}\n".encode()


def corrected(op, trial, rival):
    # Replace one interior row while scrolling by two rows at each step.
    rows = [record(op, i) for i in range(122)]
    views = []
    for tick in range(12):
        first = 2 * tick
        mid = first + 50
        rows[mid] = record(op, mid, tick + 1)
        views.append(b"".join(rows[first:first + 100]))
    mapped = views[0].count(b"\n")
    for old, data in zip(views, views[1:]):
        cut = old.find(data[:24])
        assert cut > 0 and old[cut - 1] == 10
        assert not data.startswith(old[cut:])
        a, left, right, end = _splice(old, data, cut)
        assert old[a:a + left] == data[:left]
        assert old.endswith(data[right:end])
        assert data[:left].count(b"\n") == 50
        assert data[right:end].count(b"\n") == 47
        mapped += data[left:right].count(b"\n") + data[end:].count(b"\n")
    assert mapped == 133
    assert all(trial._overlap(old, new) < 0 for old, new in zip(views, views[1:]))
    assert sum(len(rows) for rows, spans in rival._runs(views)) == 1200
    answers = improved((op, tuple(views)))
    for old, new in zip(answers, answers[1:]):
        assert all(new[i] is old[i + 2] for i in range(98) if i != 50)
    return op, tuple(views)


def transitions(op, rows):
    # Use fresh calls for all pairs so a previous index cannot mask a bad cut.
    choices = [b""]
    for size in (1, 2):
        for group in product(rows, repeat=size):
            block = b"\n".join(group)
            choices.extend((block, block + b"\n"))
    for pair in product(choices, repeat=2):
        yield op, pair


def edges(trial, rival):
    yield ("orders", (b"2 3 1 5000\n2 2 1 2499", b"2 3 1 5000\n")), (
        ((2, 3, 2, 1), (2, 2, 0, 2)), ((2, 3, 2, 1),))
    yield ("geometry", (b"9 -5 1 -5 4 3 4\n-1 +7 -3",)), (
        ((9, -5, 1, 3, 4), (-1, 7, -3, 7, -3)),)
    yield ("search", (b"z \na B a\tA b B \n",)), (
        ((b"z", ()), (b"a", (b"a", b"b"))),)
    large = (1 << 220) - 1
    yield ("orders", (f"-{large} +1\t{large} 10000".encode(),
                      b"0 0 15 000\n+1 1 2 0001", b"")), None
    yield ("geometry", (f"+10 -{large} {large} 0 0".encode(),
                        b"1 2 3", b"1 2 30\n", b"1 2 30\n1 2 3")), None

    # Complete and partial records can have the same trailing bytes.
    suffix = b"9 " + b"identical " * 25 + b"tail\n"
    common = b"xy " + b"x" * 90 + b"\n"
    first = b"A alpha\n" + common
    for before, after in ((b"89 ", b"9 "), (b"9 ", b"89 ")):
        yield ("search", (first + before + suffix[2:] + common,
                          first + after + suffix[2:] + common + b"X map",
                          after + suffix[2:] + common, common, b"")), None

    # Colliding short probes. Almost identical keys, very long common ends,
    # a changed last field, and many equal rows in different positions.
    lead = b"W" * 120
    rows = [lead + str(i % 8).encode() + b" " + b"ab " * 60 + b"same\n"
            for i in range(41)]
    views = []
    for step in range(16):
        rows = rows[1::2] + rows[::2]
        rows[step] = lead + b"0 delta" + str(step).encode() + b"\n"
        views.append(b"".join(rows).rstrip(b"\n") if step % 2 else b"".join(rows))
    yield ("search", tuple(views)), None

    groups = {
        "orders": (b"1 1 1 0", b"1 1 1 01", b"-9\t1 1 10000"),
        "geometry": (b"7 2 1", b"7 2 19", b"+7 2 19 -3\t1"),
        "search": (b"A ", b"A A", b"BA A"),
    }
    for op, rows in groups.items():
        yield (op, ()), ()
        for pair in transitions(op, rows):
            yield pair, None
        job = corrected(op, trial, rival)
        yield job, None
        series = job[1]
        yield (op, (b"", b"") + series + (b"",) + series[::-1] + series), None
        # Begin in complete disorder, then return to appends and slides.
        lines = series[0].splitlines(keepends=True)
        shuffled = b"".join(lines[1::2] + lines[::2])
        yield (op, (series[0], shuffled, shuffled, series[0]) + tuple(
            b"".join(lines[:k]) for k in (25, 30, 40, 100)) + series[1:]), None
        yield (op, tuple(data[:-1] if i % 2 else data
                         for i, data in enumerate(series))), None


def check_match():
    # Deliberately place common ends next to a different byte.
    for n in range(66):
        for k in range(n + 1):
            span = b"z" * k
            old = b"!" + span + b"a" * (n - k)
            new = b"??" + span + b"b" * (n - k)
            assert _match(old, new, 1, 2, n) == k
            assert _match(old[::-1], new[::-1], n, n, n, True) == k


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Pass the reviewed trial.py and competitor.py files.")
    trial = load("trial", sys.argv[1])
    rival = load("rival", sys.argv[2])
    methods = trial.strong, trial.optimized, rival.competitor, improved
    check_match()
    kept = []
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            op, series = job
            for direction, batch in (("forward", series), ("reverse", series[::-1])):
                kept.append(compare((seed, name, direction), (op, batch), trial, methods))
    count = 0
    for count, (job, expected) in enumerate(edges(trial, rival), 1):
        compare(count, job, trial, methods, expected)
    for result, saved in kept:
        assert all(same(result, value) for value in saved)
    print(len(kept), "generated jobs including reversals and", count, "extra jobs passed")
    print("Verified 50 + 47 reused rows per change for all three operations.")
    print("133 rows mapped versus 1,200 by both overlap controls per corrected stream.")


if __name__ == "__main__":
    main()
