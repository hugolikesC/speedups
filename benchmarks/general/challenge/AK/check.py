"""Run python3 -B check.py PATH_TO_TRIAL_PY."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def reference(kind, rows, a, b):
    if a == b:
        return None
    seq = rows[a:b]
    if kind == 'audio':
        return max(abs(x) for x in seq), sum(x ** 2 for x in seq)
    if kind == 'jobs':
        t = 0
        for length, when in seq:
            t = max(t, when) + length
        return sum(x[0] for x in seq), t
    mask = ink = 0
    for m, bits in seq:
        mask |= m
        ink = (ink & ~m) | (bits & m)
    return mask, ink


def verify(trial, payload, saved, all_paths=False):
    kind, rows, spans = payload
    expected = tuple(reference(kind, rows, a, b) for a, b in spans)
    answer = competitor(payload)
    assert type(answer) is tuple and answer == expected
    for value in answer:
        if value is not None:
            assert type(value) is tuple and len(value) == 2
            assert all(type(x) is int for x in value)
    assert trial.direct(payload) == trial.optimized(payload) == expected
    if all_paths:
        assert trial.strong(payload) == expected
    saved.append((answer, expected))


def extra(trial, seed, saved):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    full = (1 << 128) - 1
    for n in (0, 1, 2, 8, 17, 31, 32, 33, 65):
        pairs = tuple((i, j) for j in range(n, -1, -1) for i in range(j + 1))
        random_spans = tuple(tuple(sorted((pick(n+1), pick(n+1)))) for _ in range(50))
        signals = tuple(pick(21) - 10 for _ in range(n))
        jobs = tuple((pick(4), 13*i - 50 + pick(7)) for i in range(n))
        strokes = tuple((full if i % 7 == 3 else pick(256) << 120,
                         full ^ (pick(256) << 120)) for i in range(n))
        for kind, rows in (('audio', signals), ('jobs', jobs), ('paint', strokes)):
            for spans in ((), ((0, n),), ((0, 0), (n, n)), ((0, n),) * 5,
                          pairs, random_spans):
                verify(trial, (kind, rows, spans), saved)
    shifted = ((1, 9), (9, 33), (1, 33), (1, 1), (9, 33))
    verify(trial, ('audio', (0, -(1 << 65), 1 << 65, 2) * 9, shifted), saved, True)
    verify(trial, ('audio', (0,) * 11, ((0, 10), (1, 11), (2, 9))), saved)
    verify(trial, ('jobs', ((0, -2), (0, -5), (0, 1)), ((0, 2), (1, 3)) * 8), saved)
    verify(trial, ('paint', ((0, full), (full, 0), (1, full)) * 9,
                   ((1, 17), (2, 18), (0, 25), (17, 17))), saved)


def main(path):
    spec = spec_from_file_location('subject', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        for payload in trial.cases(seed).values():
            verify(trial, payload, saved, True)
        extra(trial, seed, saved)
    assert all(answer == expected for answer, expected in saved)
    print("OK", len(saved), "jobs", sum(len(a) for a, _ in saved), "replies")


if __name__ == '__main__':
    main(sys.argv[1])
