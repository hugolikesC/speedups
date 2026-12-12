"""Contract checks using generated rows and optional public audit."""
from itertools import chain, count, cycle
from random import Random
import runpy
import sys
from unittest.mock import patch

import candidate


class Key:
    """Force collisions and forbid formatting and != on individual keys."""
    def __init__(self, number):
        self.number = number

    def __hash__(self):
        return 7

    def __eq__(self, other):
        return type(other) is type(self) and self.number == other.number

    def __repr__(self):
        raise AssertionError("unexpected repr")

    def __ne__(self, other):
        raise AssertionError("unexpected !=")


class Separate(Key):
    def __hash__(self):
        return self.number

    def __eq__(self, other):
        if other.number != self.number:
            raise TypeError("values from different buckets are incomparable")
        return True


class Projection:
    __hash__ = None

    def __init__(self, values):
        self.values = values

    def __bool__(self):
        return False

    def __call__(self, x):
        return self.values[id(x)]


def batch(rows, key=None, fault=None):
    original = tuple(rows)
    before = [row[:] if type(row) is list else row for row in rows]
    keys = rows if key is None else [key(x) for x in rows]
    first = {}
    for i, k in enumerate(keys):
        first.setdefault(k, i)
    required = set(first.values())
    values = cycle((None, False, 0, (), "", b"", True, 1, ("one",)))
    answers = dict(zip(first, values))
    expected = [answers[k] for k in keys]
    by_id = {id(x): value for x, value in zip(rows, expected)}
    log = []
    error = None
    if fault is not None:
        victim, error = fault
        assert victim in required

    def fn(x):
        log.append(x)
        if error is not None and x is rows[victim]:
            raise error
        return by_id[id(x)]

    try:
        pair = candidate.run(fn, rows, key=key)
    except Exception as caught:
        assert error is not None
        assert caught is error or (isinstance(error, StopIteration)
                                   and isinstance(caught, RuntimeError))
        assert log[-1] is original[victim]
        stop = victim + 1
    else:
        assert error is None and type(pair) is tuple
        result, calls = pair
        assert type(result) is list and len(result) == len(rows)
        assert all(x is y for x, y in zip(result, expected))
        assert type(calls) is int and calls == len(log)
        stop = len(rows)

    assert len(rows) == len(original) and rows == before
    assert all(x is y for x, y in zip(rows, original))
    used = 0
    for i in range(stop):
        if used < len(log) and original[i] is log[used]:
            used += 1
        else:
            assert i not in required, f"missed first occurrence {i}"
    assert used == len(log)
    return 1


def records(keys):
    # Every raw record compares equal. Only the projection distinguishes them.
    rows = [[0] for _ in keys]
    return rows, Projection({id(x): k for x, k in zip(rows, keys)})


def cases():
    tests = batch([])
    nan = float("nan")
    tests += batch([nan, nan, float("nan"), 1, True, 2.0, 2, None, 0, False] * 90)
    for cls in (Key, Separate):
        keys = [cls(i % 23) for i in range(521)]
        tests += batch(keys) + batch(*records(keys))
    schedule = records([i % 43 for i in range(43 * 16)])
    tests += batch(*schedule)
    tests += batch(*schedule, fault=(20, StopIteration("initial period")))
    tests += batch(*records([0] * 1998))
    tests += batch(*records(list(range(53)) + [i % 9 for i in range(1700)]))
    tests += batch(*records([i % 47 if i < 800 else i % 19 for i in range(2100)]))
    blobs = [b"x" * 512 + bytes([i % 13]) + b"y" * 540 for i in range(310)]
    tests += batch(blobs) + batch(blobs[:57] + ["other", 9] + blobs[58:])
    tests += batch([x.decode("latin1") for x in blobs])
    blobs[195] = b"x" * 512 + b"!" + b"y" * 540
    tests += batch(blobs, fault=(195, KeyError("new content")))
    tests += batch([blobs[2]] * 700)
    rows, project = records(range(9))
    tests += batch(rows * 103, project) + batch([rows[0]] * 150, project)

    for i in (0, 1, 16, 17, 80, 175, 593, 1000, 1199):
        keys = [(j % 75,) for j in range(1200)]
        keys[i] = (10000 + i,)
        for args in ((keys,), records(keys)):
            tests += batch(*args)
            for error in (StopIteration("cutoff"), KeyError("cutoff")):
                tests += batch(*args, fault=(i, error))

    rng = Random(937)
    for n in [1, 7, 8, 13, 27, 84, 127, 128, 129, 511, 512, 513, 1537]:
        skew = [rng.randrange(17) if rng.random() < .7 else i for i in range(n)]
        tests += batch(skew) + batch(*records(skew))
    return tests


def check():
    if not __debug__:
        raise RuntimeError("run with assertions enabled")
    total = cases()
    # Force different planning costs without sleeping or imposing a timing test.
    for step in (100, 950, 5000):
        with patch.object(candidate, "clock", count(0, step).__next__):
            total += cases()
    rows, project = records(range(11))
    ticks = chain((0, 1200, 1300), count(100000, 100))
    with patch.object(candidate, "clock", ticks.__next__):
        total += batch(rows * 75, project)
    print(f"{total} local contract checks passed")


if __name__ == "__main__":
    check()
    if len(sys.argv) == 2:
        print(runpy.run_path(sys.argv[1])["audit"](candidate.run))
