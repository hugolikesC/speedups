"""Run with python3 -B check.py PATH/TO/trial.py."""

import importlib.util
from random import Random
import sys

from competitor import competitor, _schedule


def equal(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            equal(a, b)
    else:
        assert got == expected


def verify(target, job):
    expected = target.direct(job)
    assert type(expected) is tuple and len(expected) == len(job[1])
    equal(target.strong(job), expected)
    equal(target.optimized(job), expected)
    answer = competitor(job)
    equal(answer, expected)
    return answer, expected


def describe(target, job):
    kind, initial, steps = job
    clipped = target._clip(steps)
    visits = sum(b - a for a, b, *_ in clipped)
    if kind == "quotes" and 8 * sum(b - a for a, b, old, *_ in steps if not old) <= len(initial):
        return visits, sum(b - a for a, b, *_ in steps), 0, "forward"
    jobs = list(_schedule(len(initial), steps, kind != "paint"))
    return visits, sum(len(ids) for ids, _, _ in jobs), sum(
        len(ids) for ids, _, pair in jobs if pair is not None), "sorted"


def scripts(kind, n, draw):
    if kind == "paint":
        initial = tuple(i % 256 for i in range(n))
    elif kind == "quotes":
        initial = tuple(500 + 1000 * i for i in range(n))
    else:
        initial = tuple(str(i) for i in range(n))

    def edit(lo, hi, old):
        if kind == "paint":
            weight = (1, 64, 127, 255, 256)[int(draw() * 5)] if old else 0
            return lo, hi, weight, 128 * 256 + 99, int(draw() * 181) - 90
        if kind == "quotes":
            return lo, hi, old, int(draw() * 2001), int(draw() * 101) - 50
        return lo, hi, old, ("<" if draw() < 0.5 else "("), (">" if draw() < 0.5 else "")

    yield kind, initial, ()
    yield kind, initial, (edit(0, n, False), edit(0, n, True), edit(n, n, False))
    yield kind, initial, tuple(edit(0, n, True) for _ in range(12))
    for _ in range(20):
        ops = []
        for _ in range(18):
            a, b = sorted((int((n + 1) * draw()), int((n + 1) * draw())))
            ops.append(edit(a, b, draw() < 0.6))
            if draw() < 0.3:
                ops.append(edit(a, b, True))
        yield kind, initial, tuple(ops)
    if n == 7:
        for mask in range(1 << n):
            ops = [edit(0, n, False), edit(0, n, True), edit(1, n, True)]
            ops.extend(edit(i, i + 1, False) for i in range(n) if mask & (1 << i))
            yield kind, initial, tuple(ops)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    count = 0
    print("seed case clipped_visits competitor_visits paired_positions method")
    for seed in (1, 2):
        for name, job in target.cases(seed).items():
            saved.append(verify(target, job))
            print(seed, name, *describe(target, job))
        draw = Random(seed).random
        for kind in ("paint", "quotes", "format"):
            for n in (0, 1, 7, 32, 97):
                for job in scripts(kind, n, draw):
                    verify(target, job)
                    count += 1
    for result, expected in saved:
        equal(result, expected)
    print("OK", len(saved), "sample jobs and", count, "extra scripts")


if __name__ == "__main__":
    main(sys.argv[1])
