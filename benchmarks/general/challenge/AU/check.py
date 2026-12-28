"""Usage: python3 -B check.py /path/to/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
from sys import argv

from competitor import competitor


def verify(target, job, controls=False):
    expected = target.direct(job)
    if controls:
        assert target.strong(job) == target.optimized(job) == expected
    actual = competitor(job)
    assert type(actual) is tuple and len(actual) == len(job[3])
    for row in actual:
        assert type(row) is tuple and len(row) == 3
        assert type(row[0]) is int and type(row[1]) is int and type(row[2]) is bytes
    assert actual == expected, job
    return actual, expected


def boundaries(target):
    example = ("inventory", 1000, (9, -7), ((100, 100, 17),))
    assert verify(target, example, True)[0] == ((300, 17, b""),)
    verify(target, ("dither", 257, (1,), ((0, 514, 0), (255, 515, -3))), True)
    verify(target, ("inventory", 500, (11, -7), ((0, 500, 100), (2, 5, 1))), True)
    counts = (0, 1, 2, 7, 8, 9, 31, 32, 33, 93)
    for kind, limit, schedules in (
        ("layout", 9, ((), (9,), (2, 7), (1, 1, 8, 3, 9, 6))),
        ("layout", 255, ((1,), (255,), (37, 46, 211, 75))),
        ("dither", 1, ((), (0,), (1, 0, 1))),
        ("dither", 23, ((23, 0), (2, 4, 6), (19,))),
        ("dither", 65537, ((1, 32767),)),
        ("dispatch", 1, ((), (1, 3, 1))),
        ("dispatch", 256, ((1, 1 << 255, -1), (1 << 129,))),
        ("inventory", 0, ((), (-255, 255, 1, 0),)),
        ("inventory", 400, ((0,), (-80, 80), (-15, 21), (12, -19),
                            (253, -255, -255, 255))),
    ):
        maximum = limit - int(kind in ("dither", "dispatch"))
        for schedule in schedules:
            jobs = tuple((s, n, -3 * n) for s in (0, maximum // 2, maximum)
                         for n in counts)
            verify(target, (kind, limit, schedule, jobs))
            verify(target, (kind, limit, schedule, ()))


def small_grid(target):
    count = 0
    for kind, limit, choices in (
        ("layout", 6, range(1, 7)), ("dither", 5, range(6)),
        ("dispatch", 3, range(1, 8)), ("inventory", 5, range(-3, 4)),
    ):
        states = limit + int(kind in ("inventory", "layout"))
        jobs = tuple((s, n, s - 10) for s in range(states)
                     for n in (0, 1, 3, 8, 17, 53))
        for schedule in product(choices, repeat=3):
            verify(target, (kind, limit, schedule, jobs))
            count += 1
    return count


def random_jobs(target, seed):
    rng = Random(seed)
    for _ in range(32):
        w = rng.randrange(1, 82)
        n = rng.randrange(1, 13)
        for kind in ("layout", "dither", "dispatch", "inventory"):
            if kind == "layout":
                schedule = tuple(rng.randrange(1, w + 1) for _ in range(n))
            elif kind == "dither":
                schedule = tuple(rng.randrange(w + 1) for _ in range(n))
            elif kind == "dispatch":
                schedule = tuple(rng.randrange(1, 1 << w) for _ in range(n))
            else:
                schedule = tuple(rng.randrange(-255, 256) for _ in range(n))
            states = w + int(kind in ("inventory", "layout"))
            jobs = tuple((rng.randrange(states), rng.randrange(97),
                          rng.randrange(-100, 101)) for _ in range(9))
            verify(target, (kind, w, schedule, jobs))


def main(path):
    spec = spec_from_file_location("reviewed", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for job in jobs.values():
            saved.append(verify(target, job, True))
            verify(target, (*job[:3], job[3][::-1]))
        random_jobs(target, seed)
    boundaries(target)
    count = small_grid(target)
    assert all(actual == expected for actual, expected in saved)
    print("Both seeds, reversed jobs, boundaries, random cases and",
          count, "short schedules passed")


if __name__ == "__main__":
    main(argv[1])
