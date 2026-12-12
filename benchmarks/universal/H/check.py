"""Local generated conformance checks and optional batch timings."""
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from random import Random
from statistics import median
from sys import argv
from time import perf_counter_ns

from candidate import run


@dataclass(frozen=True, slots=True)
class Collision:
    n: int

    def __hash__(self):
        return -1


class Project:
    """A callable need not be truthy or hashable."""
    __hash__ = None

    def __bool__(self):
        return False

    def __call__(self, item):
        return item["row"][0]


class Operation(Project):
    def __init__(self, fn):
        self.fn = fn

    def __call__(self, item):
        return self.fn(item)


def records(numbers):
    return [{"row": [v, i]} for i, v in enumerate(numbers)]


def mix(x):
    y = x
    for _ in range(48):
        y = (y * 10321 + 5231) & 65535
    return None if x % 5 == 0 else y


def batch(label, items, answer, key=None, *, failure=None, at=None):
    original = items.copy()
    snapshot = deepcopy(items)
    children = [x["row"] for x in items if type(x) is dict]
    first = {}
    for i, item in enumerate(original):
        first.setdefault(item if key is None else key(item), i)
    required = set(first.values())
    if failure is not None:
        if at not in required:
            raise AssertionError("failure must be on a first occurrence")
        required = {i for i in required if i <= at}
    expected = [answer(x) for x in original] if failure is None else None
    calls = []

    def fn(x):
        calls.append(x)
        if failure is not None and x is original[at]:
            raise failure
        return answer(x)

    callback = fn if key is None else Operation(fn)
    # Repeat with the same objects to catch retained state between batches.
    for attempt in range(2):
        calls.clear()
        try:
            result = (run(callback, items) if key is None and attempt == 0
                      else run(callback, items, key))
        except Exception as exc:
            if exc is not failure and not (isinstance(failure, StopIteration)
                                           and isinstance(exc, RuntimeError)):
                raise
            failure.__traceback__ = None
        else:
            if failure is not None:
                raise AssertionError((label, "callback failure was hidden"))
            answers, count = result
            if type(answers) is not list or answers != expected:
                raise AssertionError((label, "wrong answer or list type"))
            if type(count) is not int or count != len(calls):
                raise AssertionError((label, "wrong count", count, len(calls)))

        if (items != snapshot or any(x is not y for x, y in zip(items, original))
                or any(x["row"] is not y for x, y in zip(items, children))):
            raise AssertionError((label, "input mutated"))
        # Match identities in strictly increasing order, allowing optional
        # calls on duplicates but requiring every first occurrence.
        remaining = iter(enumerate(original))
        indices = []
        for x in calls:
            i = next((i for i, item in remaining if item is x), None)
            if i is None:
                raise AssertionError((label, "invented, repeated or reordered call"))
            indices.append(i)
        if not required.issubset(indices):
            raise AssertionError((label, "missed a first occurrence"))
        if failure is not None and indices[-1] != at:
            raise AssertionError((label, "continued after callback failure"))
    return 2


def verify():
    total = 0
    project = Project()
    rng = Random(73713)
    for n in (0, 1, 2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
              127, 128, 129, 255, 256, 257, 511, 512, 513, 1024, 1535, 1536,
              1537, 4097, 16385):
        total += batch(("fresh", n), list(range(n)), lambda x: x ^ 53)
        total += batch(("equal", n), [0] * n, lambda x: None)
        total += batch(("mixed", n), [rng.randrange(37) for _ in range(n)],
                       lambda x: (None, False, 0, "", b"", (), x)[x % 7])

    legal = [None, False, 0, 0j, -0.0, True, 1.0, 1, -1, -2, "", b"", (),
             (1, 2), frozenset(), "水", b"\x00", 2**137, Ellipsis]
    values = {x: i for i, x in enumerate(legal)}
    total += batch("legal", legal * 31, values.__getitem__)
    total += batch("projected legal", records(legal * 31),
                   lambda row: values[project(row)], project)

    def typed(x):
        return type(x) is bool, type(x) is int, x

    total += batch("typed aliases", [1, True, 1.0, 1j, 0, 0j, False] * 80, typed, typed)
    total += batch("empty projected", [], project, project)
    for delay in (0, 95, 600):
        tied = [Collision(0) for _ in range(delay)] + [Collision(i % 73) for i in range(624)]
        total += batch("collisions", tied, lambda x: mix(x.n), None)
        total += batch("projected ties", records(tied), lambda x: mix(project(x).n), project)

    phases = [0] * 512 + list(range(1, 1300)) + [7, 3, 0] * 400 + list(range(400))
    for seq in (phases, phases[::-1], [2, 0] * 512, list(range(1200))):
        for calc in (mix, lambda x: mix(x) if x % 11 == 0 else x):
            total += batch("changing", seq, calc)
            total += batch("changing records", records(seq), lambda row: calc(project(row)), project)

    for kind in (ValueError, TypeError, KeyError, IndexError, RuntimeError, StopIteration):
        for pos in (0, 1, 8, 31, 63, 128, 129, 256, 639, 1024):
            numbers = [i % 5 for i in range(1025)]
            numbers[pos] = 10000
            total += batch(("plain failure", pos), numbers, mix,
                           failure=kind("callback"), at=pos)
            total += batch(("projection failure", pos), records(numbers),
                           lambda row: mix(project(row)), project,
                           failure=kind("callback"), at=pos)
    return total


def direct(fn, items, key):
    return [fn(x) for x in items], len(items)


def dictionary(fn, items, key):
    memo = {}
    missing = object()
    out = []
    for x in items:
        token = x if key is None else key(x)
        value = memo.get(token, missing)
        if value is missing:
            value = memo[token] = fn(x)
        out.append(value)
    return out, len(memo)


def timings():
    def payloads(period, n=1024):
        return [f"item-{i % period:04}".encode() for i in range(n)]

    def digest(x):
        return sha256(x).digest()

    examples = [
        ("tiny", len, lambda: payloads(64, 64), None),
        ("cheap", len, lambda: payloads(1024), None),
        ("unique", digest, lambda: payloads(1024), None),
        ("repeated", digest, lambda: payloads(16), None),
        ("cyclic", digest, lambda: payloads(512), None),
        ("changing", digest, lambda: payloads(512, 512) + payloads(1, 512), None),
        ("records", lambda x: mix(x["row"][0]),
         lambda: records(i % 32 for i in range(1024)), Project()),
    ]
    order = [direct, dictionary, run]
    rng = Random(895)
    print("Median microseconds per batch, including setup")
    print("input         direct       dict   selector    fn calls")
    for label, fn, make, key in examples:
        expected = direct(fn, make(), key)[0]
        samples = {method: [] for method in order}
        counts = []
        for i in range(14):
            rng.shuffle(order)
            for method in order:
                items = make()
                start = perf_counter_ns()
                out, count = method(fn, items, key)
                elapsed = perf_counter_ns() - start
                if out != expected:
                    raise AssertionError(label)
                del out
                if i:
                    samples[method].append(elapsed)
                    if method is run:
                        counts.append(count)
        times = [median(samples[m]) / 1000 for m in (direct, dictionary, run)]
        print(f"{label:10}", *(f"{x:10.2f}" for x in times), f"{median(counts):10}")


if __name__ == "__main__":
    print(verify(), "generated checks passed")
    if "--timings" in argv:
        timings()
