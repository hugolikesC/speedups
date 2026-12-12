"""Test the C batch loop against an independent last-distinct reference."""
from functools import partial
from random import Random
from sys import maxsize

from flat import run


def require(test, label):
    if not test:
        raise AssertionError(label)


def rejects(exc, action):
    try:
        action()
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def exercise(seed):
    rng = Random(seed)
    keys = ["", "x", "μ", "á", "\0", "é", "e\u0301", "b", "no", "yes",
            "1", "09", "\ud800", *map(str, range(10, 100))]
    vals = [None, 0, b"hi", "", ("v",), -77, 1.2]
    answers = {key: vals[i % len(vals)] for i, key in enumerate(keys)}
    for k in (1, 2, 8, 16, 64, 104, maxsize + 11):
        previous = []
        observed = []

        def fn(q):
            observed.append(q)
            return answers[q]

        def source():
            reusable = []
            for row in rows:
                reusable[:] = row
                yield reusable

        rows = [rng.choices(keys, k=rng.randrange(128)) for _ in range(60)]
        original = [row.copy() for row in rows]
        result = run(fn, source(), k)
        for row in rows:
            missing = []
            known = set(previous)
            for q in row:
                if q not in known:
                    missing.append(q)
                    known.add(q)
                if q in previous:
                    previous.remove(q)
                previous.append(q)
                if len(previous) > k:
                    del previous[0]
            observed.clear()
            actual = next(result)
            require(observed == missing, "wrong misses")
            require(len(row) == len(actual) and
                    all(a is answers[q] for a, q in zip(actual, row)), "wrong values")
            actual.clear()
        require(next(result, None) is None and original == rows, "source changed")


def errors():
    class Str(str):
        pass

    class Batch(list):
        pass

    for batch in ([Str("a")], [b"a"], ["ok", 3], Batch(["v"]), ("x",)):
        rejects(TypeError, partial(next, run(len, [batch], 3)))
    for value in (True, 2.5, None):
        rejects(TypeError, partial(next, run(len, [], value)))
    for value in (0, -32, -maxsize-100):
        rejects(ValueError, partial(next, run(len, [], value)))

    def stop(q):
        raise StopIteration(q)

    def fail(q):
        raise KeyError(q)

    def again(q):
        return next(iterator)

    iterator = run(again, [["x"]], 1)
    rejects(ValueError, partial(next, iterator))
    rejects(RuntimeError, partial(next, run(stop, [["a"]], 3)))
    rejects(KeyError, partial(next, run(fail, [["a"]], 1)))

    # Mutation violates the contract. Still test that a shortened list
    # cannot cause an out-of-range native access.
    source = ["a", "b", "c"]

    def shorten(q):
        source.clear()
        return q

    rejects(IndexError, partial(next, run(shorten, [source], 1)))


if __name__ == "__main__":
    for seed in range(12):
        exercise(seed)
    errors()
    print("5,040 batch replays, typed errors, mutation and reentry checks passed.")
