"""Run with the path of the reviewed trial.py as the first argument."""

from fractions import Fraction
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def covers(points, ring):
    hits = 0
    for i, j in zip(ring, ring[1:] + ring[:1]):
        x, y = points[i]
        u, v = points[j]
        if min(y, v) <= 0 < max(y, v):
            intersection = x + (u - x) * Fraction(-y, v - y)
            hits += intersection > 0
    return hits % 2 == 1


def oracle(payload):
    _, initial, faces, edits = payload
    points = list(initial)
    answers = []
    for i, value in edits:
        points[i] = value
        answers.append(any(covers(points, face) for face in faces))
    return tuple(answers)


def verify(trial, payload):
    original = repr(payload)
    assert len(original) < 2**20
    expected = oracle(payload)
    for method in (special, trial.direct, trial.strong, trial.optimized):
        result = method(payload)
        assert type(result) is tuple and all(type(x) is bool for x in result)
        assert result == expected, (method.__name__, payload, expected, result)
        assert repr(payload) == original
    return expected


def edges():
    points = ((-2, -2), (2, -2), (2, 2), (-2, 2))
    faces = ((0, 1, 2), (2, 3, 0))
    changes = ((2, (0, 0)), (2, (0, 0)), (0, (3, 0)), (1, (-4, 0)),
               (2, (4, 0)), (3, (2, 2)), (0, (-2, -2)), (1, (2, -2)))
    yield "coverage", points, faces, ()
    yield "coverage", points, faces, changes
    yield "coverage", points, tuple(face[::-1] for face in faces), changes
    yield "coverage", points, ((1,), (0, 1), (2, 2, 1, 0, 1)), changes
    yield "coverage", points, ((0, 1, 2, 3),) * 70, changes
    # Exercise repeated vertices, backtracking and both edge orientations.
    for ring in product(range(3), repeat=4):
        yield "coverage", points, (ring,), changes


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    titles = label()
    assert type(titles) is tuple and len(set(titles)) == len(titles) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in titles)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            assert previous.get(name) != payload
            previous[name] = payload
            expected = verify(trial, payload)
            assert set(expected) == {True, False}
            saved.append((special(payload), expected))
            _, points, faces, edits = payload
            print(seed, name, len(points), len(faces), len(edits), sum(expected))
    count = 0
    for payload in edges():
        verify(trial, payload)
        count += 1
    assert all(result == expected for result, expected in saved)
    print(count, "additional cases passed")


if __name__ == "__main__":
    main(sys.argv[1])
