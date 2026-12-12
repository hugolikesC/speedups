"""Local contract checks and a fresh-batch comparison. Run with python3 -B check.py."""
from dataclasses import dataclass
from json import loads
from operator import itemgetter
from random import Random
from statistics import median
from time import perf_counter_ns

from candidate import run


@dataclass(frozen=True)
class Collision:
    number: int

    def __hash__(self):
        return 3


def check():
    rng = Random(59108)
    tests = 0
    for n in (0, 1, 2, 19, 20, 21, 127, 128, 129, 529, 530, 1042, 2049):
        for size in (1, 7, 80, n + 1):
            keys = [rng.randrange(size) for _ in range(n)]
            rows = [[x, i] for i, x in enumerate(keys)]
            snapshot = [r.copy() for r in rows]
            seen = []

            def fn(row):
                value, i = row
                assert row is rows[i]
                seen.append(i)
                return None if value % 3 == 0 else (value,)

            answers, calls = run(fn, rows, itemgetter(0))
            assert type(answers) is list and rows == snapshot
            assert answers == [None if x % 3 == 0 else (x,) for x in keys]
            assert type(calls) is int and calls == len(seen)
            assert seen == sorted(set(seen))
            first = {}
            for i, x in enumerate(keys):
                first.setdefault(x, i)
            assert set(first.values()).issubset(seen)
            tests += 1

    for items in ([None, 0, False, 0.0, True, 1, 1.0, (), b""] * 150,
                  [Collision(i % 61) for i in range(1028)]):
        for _ in range(2):
            seen = []

            def fn(x):
                seen.append(x)
                return None if x is None else tuple(loads("[1,2,3]")) + (x,)

            answers, calls = run(fn, items)
            assert answers == [None if x is None else (1, 2, 3, x) for x in items]
            assert len(set(items)) <= calls == len(seen) <= len(items)
            assert list(map(id, dict.fromkeys(seen))) == list(map(id, dict.fromkeys(items)))
            if isinstance(items[0], Collision):
                where = {id(x): i for i, x in enumerate(items)}
                positions = [where[id(x)] for x in seen]
                assert positions == sorted(set(positions))
            tests += 1

    for key in (None, abs):
        for stop in (0, 1, 16, 17, 136, 529, 1041):
            for error in (KeyError, StopIteration, ValueError):
                marker, seen = error("cutoff"), []

                def fn(i):
                    seen.append(i)
                    if i == stop:
                        raise marker
                    return tuple(loads(f"[{i},1]"))

                try:
                    run(fn, list(range(1042)), key)
                except BaseException as exc:
                    assert exc is marker or (error is StopIteration and isinstance(exc, RuntimeError))
                else:
                    raise AssertionError("callback exception lost")
                assert seen == list(range(stop + 1))
                tests += 1
    print(tests, "contract checks passed")


def direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def dictionary(fn, items, key):
    # One lookup per hit and a private sentinel so None can be cached.
    memo, missing = {}, object()
    get, put = memo.get, memo.setdefault
    if key is None:
        out = [v if (v := get(x, missing)) is not missing else put(x, fn(x)) for x in items]
    else:
        out = [v if (v := get(k := key(x), missing)) is not missing
               else put(k, fn(x)) for x in items]
    return out, len(memo)


def examples(n):
    def parse(text):
        return tuple(loads(text))

    def text(i):
        return f"[{i},12,-9,0]"

    def windows():
        return [tuple((i*j + j*j) % 37 for j in range(9)) for i in range(n)]

    yield "short labels", len, lambda: [text(i) for i in range(n)], None
    yield "window median", median, windows, None
    yield "repeated parsing", parse, lambda: [text(i % 32) for i in range(n)], None
    yield "unique parsing", parse, lambda: [text(i) for i in range(n)], None

    def records():
        return [[text(i if i % 2 else i % 48), i] for i in range(n)]
    yield "mixed records", lambda r: parse(r[0]), records, itemgetter(0)

    def rows():
        return [[i % 5, 1, 3, 0] for i in range(n)]
    yield "costly projection", sum, rows, lambda r: tuple(sorted(r))


def compare():
    n = 2048
    rng = Random(65317)
    methods = [direct, dictionary, run]
    print("Median microseconds per 2048-item batch over 7 rounds")
    print(f"{'Example':20} {'direct':>10} {'dictionary':>12} {'adaptive':>10}   real calls (range)")
    for name, fn, make, key in examples(n):
        expected, _ = direct(fn, make(), key)
        _, minimum = dictionary(fn, make(), key)
        samples = {m: [] for m in methods}
        counts = []
        for _ in range(7):
            order = methods.copy()
            rng.shuffle(order)
            for method in order:
                items = make()
                start = perf_counter_ns()
                result, calls = method(fn, items, key)
                elapsed = perf_counter_ns() - start
                assert result == expected and minimum <= calls <= n
                samples[method].append(elapsed / 1000)
                if method is run:
                    counts.append(calls)
                del result, items
        a, b, c = (median(samples[m]) for m in methods)
        print(f"{name:20} {a:10.2f} {b:12.2f} {c:10.2f}   {min(counts)}–{max(counts)}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for verification")
    check()
    compare()
