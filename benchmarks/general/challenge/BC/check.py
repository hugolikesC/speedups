"""Pass the reviewed trial.py as the sole argument. Use Python 3.10+."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def verify(target, job):
    expected = target.direct(job)
    answer = competitor(job)
    exact(answer, expected)
    exact(target.strong(job), expected)
    exact(target.optimized(job), expected)
    return answer, expected


def tiny(target, kind, values):
    triples = tuple(product(values, repeat=3))
    count = 0
    verify(target, (kind, (), ()))
    verify(target, (kind, (), (((), 0), ((), 0))))
    for original in triples:
        for after in triples:
            patch = ((2, after[2]), (0, original[0]), (0, after[0]), (1, after[1]))
            requests = (((), 3), (patch, 0), ((), 2), ((), 3),
                        (((0, original[0]),), 1), ((), 3),
                        (((2, original[2]), (1, original[1])), 2), ((), 3))
            got, _ = verify(target, (kind, original, requests))
            exact(got[0], got[-1])
            count += 1
    return count


def resets(target):
    rel = (None, 1, 2, -1, 4)
    absolute = (0, -5, 2, 0, 3)
    steady = (None, 2, 1, -2, 5)
    base = (rel,) * 130
    requests = (
        (((64, absolute), (0, absolute), (63, absolute)), 0),
        ((), 129), ((), 130),
        (((0, rel), (64, steady), (63, rel), (64, rel)), 1),
        ((), 130), (((0, steady),), 128), ((), 130),
        (((129, absolute), (4, absolute), (100, steady)), 0),
        (((4, rel), (129, rel), (100, rel), (0, rel)), 130),
    )
    got, _ = verify(target, ("sensor", base, requests))
    exact(got[-1], target.direct(("sensor", base, (((), 130),)))[0])


def main():
    spec = spec_from_file_location("reviewed_trial", sys.argv[1])
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    retained = []
    for seed in (1, 2):
        data = target.cases(seed)
        assert tuple(data) == ("first", "second", "third", "adverse")
        for job in data.values():
            retained.append(verify(target, job))

    total = tiny(target, "stock", (-80, 0, 75))
    total += tiny(target, "document", ("* ", "", "* next"))
    total += tiny(target, "sensor", ((None, 1, 2, 3, 4), (0, 9, 0, 1, 0),
                                     (None, -4, 0, 1, 0)))
    resets(target)
    for reply, expected in retained:
        exact(reply, expected)
    print("Passed 8 generated jobs,", total, "tiny change sequences, empty jobs and reset edits.")


if __name__ == "__main__":
    main()
