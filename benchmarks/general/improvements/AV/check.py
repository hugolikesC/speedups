"""Differential checks on reviewed local inputs and constructed edge cases."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(answer, expected):
    if type(answer) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(answer) == len(expected) and all(exact(a, b) for a, b in zip(answer, expected))
    return answer == expected


def verify(methods, name, payload):
    expected = methods[0](payload)
    assert type(expected) is tuple
    for method in methods[1:]:
        got = method(payload)
        if not exact(got, expected):
            if type(got) is not tuple or len(got) != len(expected):
                raise AssertionError((name, method.__name__, "reply shape", got))
            i = next(i for i in range(len(got)) if not exact(got[i], expected[i]))
            raise AssertionError((name, method.__name__, i, got[i], expected[i]))
    return len(expected)


def source(tag):
    if tag == "press":
        return (0, 5, 2), (0, 7, 2)
    if tag == "wrap":
        return 1, 40
    return (125, 130, 128, 0), (19, 20, 21, 255)


def change(tag, j):
    if tag == "press":
        return (j % 9) * (1 << 68), 1 + j % 9, 1 + (j * 5) % 13
    if tag == "wrap":
        return (0, 40, 20, 19, 2, 39, 1)[j % 7]
    return (j % 256, (13 * j) % 256, (255 - j) % 256,
            (0, 1, 127, 128, 254, 255)[j % 6])


def boundaries(tag, n):
    item, other = source(tag)
    # Stop in a repair, revisit an earlier prefix, then resume to the end.
    events = [0, n, (0, other), min(n, 3), 0, min(n, 6), n, n]
    # Rebuild incomplete leaves and revisit both sides of disjoint edits.
    events.extend(range(n + 1))
    for j in range(12):
        i = (j * 11 + n // 2) % n
        value = change(tag, j)
        events.extend(((i, value), (n - 1, other), (i, value), i, i + 1, n))
    events.extend(((0, other), (0, item), (n - 1, item), n, 0))
    events.extend(range(n, -1, -1))
    return tag, (item,) * n, tuple(events)


def mixed(tag, seed, promote):
    item, other = source(tag)
    n = 97
    rng = Random(seed).random
    if promote:
        initial = (item,) * n
        events = [n, (0, other), n]
    else:
        initial = tuple(change(tag, int(rng() * 500)) for _ in range(n))
        events = [n, (n - 1, other), n - 2]
    for j in range(55):
        i = int(rng() * n)
        for _ in range(j % 6):
            events.append((int(rng() * n), change(tag, int(rng() * 500))))
        events.extend(((i, change(tag, j)), int(rng() * (n + 1)), n))
    return tag, initial, tuple(events)


def alternating(n, edits):
    events = [n]
    for j in range(edits):
        events.extend(((0, 1 if j % 2 else 40), n))
    return "wrap", (1,) * n, tuple(events)


def rounding_probe(methods):
    # The press description does not specify the numeric representation.
    # Report this separately so integer-only comparisons stay interpretable.
    payload = "press", ((0, 0.1, 0.05),) * 9, (9, (0, (0, 0.2, 0.05)), 9)
    expected = methods[0](payload)
    mismatches = []
    for method in methods[1:]:
        got = method(payload)
        if not exact(got, expected):
            print("decimal durations mismatch", method.__name__, "expected", expected, "got", got)
            mismatches.append(method)
    if improved in mismatches:
        raise AssertionError("improved failed the rounding probe")
    print("decimal durations probe", len(expected), "replies per method,",
          len(mismatches), "control mismatches")


def additional():
    exact = (0, 5, 2)
    half = (0, 5.5, 2.25)
    yield "fractional start", ("press", (half,) * 72, (72, (0, (0, 4.5, 2.75)), 64, 72))
    yield "fractional edit", ("press", (exact,) * 72, (72, (2, half), 3, 72))
    yield "fractional suffix", ("press", (exact,) * 71 + (half,), (65, (0, (0, 7, 2)), 65, 72))
    yield "fractional after index", ("press", (exact,) * 72,
                                    (72, (0, (0, 7, 2)), 72, (8, half), 9, 72))
    yield "line shift", ("wrap", (1, 1, 0, 40, 1), (5, (0, 40), 5, 3, (0, 1), 5))
    yield "line count budget", ("wrap", (20, 19, 0) * 33,
                                (99,) + (49, 50) * 72 + ((40, 30), 41, 99))
    yield "stale break flags", ("wrap", (39, 1, 0) * 33,
                               (99, (96, 0), (43, 0), 78, 74, 97, 99, (0, 2), 1, 87))
    yield "alpha rounding", ("blend", ((0, 1, 254, 128), (1, 255, 42, 127)),
                             (1, 2, (0, (254, 100, 4, 0)), 2, (1, (42, 0, 255, 255)), 2))
    events = [121]
    for j in range(40):
        events.extend(((0, (j, j + 1, j + 2, 255)), 121))
    yield "fresh channel inputs", ("blend", ((127, 127, 127, 1),) * 121, tuple(events))
    # Opposite targets have disjoint fixed intervals. Low inputs remain
    # distinct while advancing once per pair, so point reuse fails too.
    contrary = ((0, 0, 0, 0),) + ((255, 255, 255, 1), (0, 0, 0, 1)) * 60
    yield "opposed dabs", ("blend", contrary, tuple(events))
    events = [64]
    for c in (0, 254, 255, 253, 0, 255, 1):
        events.extend(((0, (c, 255 - c, c, 255)), 64, 33, 32))
    events.extend(((32, (0, 255, 127, 255)), 64, (32, (127, 127, 127, 1)), 64))
    yield "fixed interval endpoints", ("blend", ((127, 127, 127, 1),) * 64, tuple(events))
    events = [137]
    for j in range(24):
        events.extend(((0, (10, 11 + j, 12, 255)), 137))
    yield "one channel changes", ("blend", ((0, 0, 0, 0),) * 137, tuple(events))
    for tag in ("wrap", "press", "blend"):
        item, other = source(tag)
        yield tag + " empty", (tag, (), (0, 0))
        events = (96,) + ((0, other), (0, item)) * 40 + (0, 96)
        yield tag + " cancelled edits", (tag, (item,) * 96, events)
        events = (121, (2, other), (73, other), (55, other), (1, other),
                  1, 2, 56, 74, 121, (100, other), 55, 101, 121)
        yield tag + " scattered", (tag, (item,) * 121, events)
        for n in (1, 7, 8, 9, 15, 16, 17, 18, 23, 24, 25, 31, 32, 33, 63, 64, 65, 95, 129):
            yield (tag, n), boundaries(tag, n)


def main():
    _, program, rival = sys.argv
    original = load("original", program)
    competitor = load("alternative", rival).competitor
    methods = original.direct, original.strong, original.optimized, competitor, improved
    jobs = replies = 0
    for seed in (1, 2):
        for kind, payload in original.cases(seed).items():
            count = verify(methods, (seed, kind), payload)
            jobs += 1
            replies += count
            print("seed", seed, kind, count, "replies")
        for tag in ("press", "wrap", "blend"):
            for promote in (False, True):
                replies += verify(methods, (seed, tag, "mixed", promote), mixed(tag, seed, promote))
                jobs += 1
    for name, payload in additional():
        replies += verify(methods, name, payload)
        jobs += 1
    replies += verify(methods, "persistent wrap", alternating(512, 32))
    jobs += 1
    print("all methods matched on", jobs, "jobs,", replies, "ordered replies per method")
    rounding_probe(methods)


if __name__ == "__main__":
    main()
