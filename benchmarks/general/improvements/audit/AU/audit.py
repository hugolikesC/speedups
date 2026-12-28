"""Differential tests and a whole-period reduction for ordered schedules."""

import importlib.util
from itertools import product
from math import gcd
import sys


def load(name, source):
    # The two input modules must be inspected before running this checker.
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    """Expand the small inputs and account for every event independently."""
    kind, limit, schedule, requests = job
    if kind == "dispatch":
        schedule = tuple(tuple(w for w in range(limit) if mask >> w & 1)
                         for mask in schedule)
    answers = []
    for state, rounds, total in requests:
        emitted = []
        for value in schedule * rounds:
            if kind == "layout":
                free = limit - state
                if free < value:
                    emitted.append(state)
                    total += free * free
                    state = 0
                state += value
            elif kind == "dither":
                gain, state = divmod(state + value, limit)
                emitted.append(gain)
                total += gain
            elif kind == "dispatch":
                gap, chosen = min(((w - state) % limit, w) for w in value)
                emitted.append(chosen)
                total += gap
                state = (chosen + 1) % limit
            elif kind == "inventory":
                raw = state + value
                state = min(limit, max(0, raw))
                correction = state - raw
                if correction:
                    emitted.extend((int(correction < 0), abs(correction)))
                    total += max(0, correction)
            else:
                raise ValueError(kind)
        answers.append((state, total, bytes(emitted)))
    return tuple(answers)


def reduce_period(job, max_period=64):
    """Propose a short period on a bounded prefix, then verify it everywhere."""
    kind, limit, word, requests = job
    n = len(word)
    if n < 2 or not requests:
        return job, 0
    probe = min(n, 2 * max_period)
    borders = [0] * probe
    matched = checks = 0
    for i in range(1, probe):
        while True:
            checks += 1
            if word[i] == word[matched]:
                matched += 1
                break
            if matched == 0:
                break
            matched = borders[matched - 1]
        borders[i] = matched
    length = probe - matched
    copies, remainder = divmod(n, length)
    if length > max_period or copies == 1 or remainder:
        return job, checks
    for i in range(probe, n):
        checks += 1
        if word[i] != word[i - length]:
            return job, checks
    longer = tuple((s, r * copies, t) for s, r, t in requests)
    return (kind, limit, word[:length], longer), checks


def verify(label, job, result, expected):
    if type(result) is not tuple or len(result) != len(expected):
        raise AssertionError((label, job, result, expected))
    for index, (actual, correct) in enumerate(zip(result, expected)):
        if (type(actual) is not tuple or len(actual) != 3
                or type(actual[0]) is not int or type(actual[1]) is not int
                or type(actual[2]) is not bytes or actual != correct):
            raise AssertionError((label, job, index, actual, correct))


def check_detector():
    """Compare the bounded detector with explicit divisors on binary words."""
    count = 0
    for n in range(1, 11):
        for word in product((1, 2), repeat=n):
            job = ("layout", 3, word, ((0, 3, -1),))
            for bound in range(1, 5):
                width = next((p for p in range(1, min(bound, n // 2) + 1)
                              if n % p == 0 and word[:p] * (n // p) == word), n)
                expected = ("layout", 3, word[:width], ((0, 3 * (n // width), -1),))
                actual, _ = reduce_period(job, bound)
                if actual != expected:
                    raise AssertionError((word, bound, expected, actual))
                count += 1
    return count


def histories(states, horizons):
    return tuple((s, r, (1 - 2 * (r % 2)) * (10**42 + s))
                 for r in horizons for s in states)


def tiny():
    for kind, limits in (("layout", range(1, 5)), ("dither", range(1, 6)),
                         ("dispatch", range(1, 4)), ("inventory", range(4))):
        for limit in limits:
            alphabet = {"layout": range(1, limit + 1),
                        "dither": range(limit + 1),
                        "dispatch": range(1, 1 << limit),
                        "inventory": range(-2, 3)}[kind]
            states = range(limit + int(kind in ("layout", "inventory")))
            requests = histories(states, (0, 1, 2, 3, 7))
            for length in range(4):
                for schedule in product(alphabet, repeat=length):
                    yield kind, limit, schedule, requests


def edges():
    for kind, limit in (("layout", 1), ("dither", 1),
                        ("dispatch", 1), ("inventory", 0)):
        yield kind, limit, (1,), ()

    # A shared full cycle, sparse partial windows crossing the origin, and
    # many offsets that all fall on a single row.
    yield "dither", 12, (0, 12, 5, 3, 12), histories(range(12), (0, 4, 13, 31))
    levels = (0, 100, 2, 0, 8, 2)
    windows = tuple(((k * sum(levels)) % 100 + z, n, z - k)
                    for k, n in ((24, 3), (5, 2), (8, 1), (8, 4), (20, 0))
                    for z in range(4))
    yield "dither", 100, levels, windows
    yield "dither", 7, (2, 0, 7, 5), histories(range(7), (1, 3, 8))
    yield "dither", 11, (0, 1, 3) * 19, histories(range(11), (1, 8, 14))

    # Late synchronization with a prefix, a wrapped cursor and byte 255.
    full = (1 << 256) - 1
    masks = (full, full ^ 1, 1 << 255, 1, 5, 11, full, 3, 8)
    yield "dispatch", 256, masks, histories((255, 0, 1, 2, 180), (0, 1, 3, 17))
    yield "dispatch", 256, (full, full), ((255, 1, -10),)
    yield "dispatch", 31, ((1 << 31) - 1,) * 32, ((0, 31, 0),)

    # Crossing a wall from either side, grazing both, and silent drift.
    for change in ((255, -255, -1, 1), (-255, 255, 1, -1), (-127, 255, -128),
                   (-1, 3, -2, -1), (1, -3, 2, 1), (2, -1) * 67):
        yield "inventory", 255, change, histories((0, 1, 127, 254, 255), (0, 1, 2, 9))
    yield "inventory", 10**60, (255, 0, -254) * 17, ((10**30, 32, -10**80),)

    yield "layout", 255, (255, 1, 254, 2, 2), histories(range(256), (0, 1, 2, 9))
    yield "layout", 19, (1, 6, 13, 5, 1, 1, 7), histories(range(20), (2, 33, 4))


def main(trial_path, improved_path):
    direct = load("original", trial_path).direct
    improved = load("subject", improved_path).improved
    print("Detector comparisons against explicit repetition", check_detector())
    saved = []
    jobs = requests = reduced = 0

    def check(job, keep=False):
        nonlocal jobs, requests, reduced
        jobs += 1
        requests += len(job[3])
        expected = reference(job)
        smaller, comparisons = reduce_period(job)
        reverse = (*job[:3], job[3][::-1])
        trials = [("direct", direct, job, expected),
                  ("improved", improved, job, expected),
                  ("reversed", improved, reverse, expected[::-1])]
        if smaller is not job:
            reduced += 1
            trials.extend((("short direct", direct, smaller, expected),
                           ("short improved", improved, smaller, expected)))
        for label, function, payload, answer in trials:
            try:
                result = function(payload)
            except Exception as exc:
                raise AssertionError((label, payload, repr(exc))) from exc
            verify(label, payload, result, answer)
            if keep:
                saved.append((label, payload, result, answer))
        return expected, smaller, comparisons

    for job in tiny():
        check(job)
    for job in edges():
        check(job, True)

    for length in (64, 65):
        motif = (1,) + (2,) * (length - 1)
        job = ("layout", 255, motif * 4, ((0, 2, 1),))
        _, candidate, _ = check(job, True)
        assert (candidate is job) == (length > 64)

    # One short request can trigger a complete trace of equivalent phases.
    for lines in (2, 3, 5, 8, 16):
        copies = 85 * lines + 1
        word = (1, 2) * copies
        for name, items in (("whole", word), ("truncated", word[:-1]),
                            ("edited", word[:-1] + (3,))):
            job = ("layout", 255, items, ((0, 1, 0),))
            answer, reduced_job, checks = check(job, True)
            if name == "whole":
                assert answer == ((3, 0, bytes([255]) * lines),)
                assert reduced_job[2] == (1, 2)
                print("Derived trace lengths", copies // gcd(85, copies), "and", 1)
            else:
                assert reduced_job is job
            if lines == 16:
                print(name, "items", len(items), "comparisons", checks,
                      "retained period", len(reduced_job[2]))
    for label, job, result, expected in saved:
        verify("saved " + label, job, result, expected)
    print("Jobs", jobs, "requests", requests, "shortened jobs", reduced,
          "retained batches", len(saved))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Expected trial.py and improved.py as arguments")
    main(*sys.argv[1:])
