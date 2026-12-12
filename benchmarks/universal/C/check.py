"""Adversarial checks and a small local, fresh-input comparison."""
import json
from operator import itemgetter
from random import Random
from statistics import median
from time import perf_counter_ns

if __package__:
    from .candidate import run
else:
    from candidate import run


class Collision:
    """Distinct instances, constant hash, equality by label, no ordering."""

    __slots__ = ("label",)

    def __init__(self, label):
        self.label = label

    def __hash__(self):
        return 0

    def __eq__(self, other):
        return isinstance(other, Collision) and self.label == other.label


class Projection:
    def __bool__(self):
        return False

    def __call__(self, row):
        return row[1]


def check(labels, key=None, *, tag=0, stop=None, error=None):
    items = ([Collision(v) for v in labels] if key is None
             else [[i, v] for i, v in enumerate(labels)])
    originals = tuple(items)
    index = {id(x): i for i, x in enumerate(items)}
    first = {}
    groups = [first.setdefault(x if key is None else key(x), i)
              for i, x in enumerate(items)]
    expected = [None if i % 5 == 0 else (tag, i) for i in groups]
    assert stop is None or groups[stop] == stop
    seen = []

    def fn(x):
        i = index[id(x)]
        assert x is originals[i], "synthesized input"
        seen.append(i)
        if groups[i] == stop:
            raise error
        return expected[i]

    def guarded(x):
        if stop is not None:
            assert x[0] <= stop, "projection inspected a later item"
        return key(x)

    project = guarded if key is not None and stop is not None else key
    # Reuse the same function, projection and items in consecutive calls.
    for _ in range(2 if stop is None else 1):
        seen.clear()
        try:
            result = run(fn, items, project)
        except Exception as exc:
            if exc is not error and not (
                isinstance(error, StopIteration) and isinstance(exc, RuntimeError)
            ):
                raise
            assert seen and seen[-1] == stop, ("wrong failure position", stop)
        else:
            assert stop is None, ("lost callback exception", stop, error)
            answers, count = result
            assert type(answers) is list and answers == expected, "wrong answers"
            assert type(count) is int and count == len(seen), "wrong call count"
        assert seen == sorted(set(seen)), "repeated or reordered evaluation"
        assert set(groups[:stop]) <= set(seen), "skipped first occurrence"
        assert len(items) == len(originals)
        for i, x in enumerate(items):
            assert x is originals[i], "replaced or reordered input"
            assert (x.label == labels[i] if key is None else x == [i, labels[i]])


def verify():
    project = itemgetter(1)
    mixed = [None, False, 0, -0.0, 1, True, 1.0, -1, -2, "", b"", (), (1,)]
    for size in (0, 1, 2, 7, 16, 33, 65, 127, 257):
        check([(i * 37) % 53 for i in range(size)])
    check([], Projection())
    check(mixed * 20, Projection())
    check([0] * 1025, project)  # Every answer is None.
    for tag in (1, 2):
        check(mixed * 32, project, tag=tag)
        check(list(range(257)) + [i % 7 for i in range(513)], project, tag=tag)

    # The failing key is new. Its duplicates, if evaluated, would fail too.
    for boundary in (1, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
        for stop in (boundary - 1, boundary, boundary + 1):
            labels = [i % 5 if i < 256 else i for i in range(stop + 9)]
            labels[stop] = ("failure", stop)
            check(labels, project, stop=stop, error=StopIteration(stop))
            fault = (KeyError, TypeError, ValueError)[stop % 3]
            check(labels, project, stop=stop, error=fault(stop))
            check([9] * stop + [4, 9, 4], stop=stop, error=StopIteration(stop))
    check([2, 2, 1, 4, 3], stop=3, error=LookupError("collisions"))
    check(mixed * 32, project, tag=3)  # A successful batch after failures.
    rng = Random(909)
    for _ in range(36):
        labels = []
        for count in (1, 47, 257, 681, 113):
            labels.extend(rng.choices(range(rng.choice([1, 7, 52, 129])), k=count))
        check(labels, project)
    print("Candidate correctness checks passed")


def payload_size(data):
    """A record may describe a payload or contain the bytes themselves."""
    if data.startswith(b"{"):
        return json.loads(data)["size"]
    return len(data)


def batch(shape):
    descriptors = [b'{"size":%d,"format":"raw"}' % (i % 20 + 1) for i in range(800)]
    packets = [(b"raw" + i.to_bytes(2, "big")).ljust(2048, b"x") for i in range(1200)]
    if shape == "unique":
        return packets
    if shape == "repeated":
        return descriptors
    if shape == "packets-first":
        return packets + descriptors
    items = descriptors + packets
    if shape == "shuffled":
        Random(328).shuffle(items)
    return items


def direct(fn, items):
    return [fn(x) for x in items], len(items)


def dictionary(fn, items):
    seen, out = {}, []
    get = seen.get
    absent = object()
    for x in items:
        value = get(x, absent)
        if value is absent:
            value = seen[x] = fn(x)
        out.append(value)
    return out, len(seen)


class _Lookup(dict):
    __slots__ = ("fn",)

    def __missing__(self, x):
        self[x] = value = self.fn(x)
        return value


def lookup(fn, items):
    seen = _Lookup()
    seen.fn = fn
    return [seen[x] for x in items], len(seen)


def timings():
    methods = [direct, dictionary, lookup, run]
    rng = Random(829)
    print("Seven shuffled rounds, median microseconds and median adaptive calls")
    print("order             direct   dictionary    lookup       run     calls")
    for shape in ("headers-first", "packets-first", "shuffled", "repeated", "unique"):
        expected, upper = direct(payload_size, batch(shape))
        lower = len(set(batch(shape)))
        times = {fn: [] for fn in methods}
        calls = {fn: [] for fn in methods}
        for _ in range(7):
            for fn in rng.sample(methods, len(methods)):
                xs = batch(shape)
                start = perf_counter_ns()
                values, count = fn(payload_size, xs)
                elapsed = perf_counter_ns() - start
                times[fn].append(elapsed / 1000)
                assert values == expected and lower <= count <= upper
                calls[fn].append(count)
                del values, xs
        print(f"{shape:14}", *(f"{median(times[fn]):9.1f}" for fn in methods),
              f"{median(calls[run]):8}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run these checks with assertions enabled")
    verify()
    timings()
