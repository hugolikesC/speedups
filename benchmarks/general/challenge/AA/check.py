"""Usage: python3 -B check.py PATH_TO_TRIAL_PY"""

import importlib.util
from itertools import product
import sys

from competitor import competitor


def verify(target, payload):
    answer = target.direct(payload)
    assert type(answer) is tuple and len(answer) == len(payload[2])
    assert all(type(v) is int for v in answer)
    for method in (target.strong, target.optimized, competitor):
        result = method(payload)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == answer, (method.__name__, payload[0], result, answer)
    return result, answer


def extra():
    options = (
        ("exposure", ((0, 0), (1, 3), (2, 5), (0, 5)),
         ((2, 1, b"\0\x7f\xff"), (-3, 2, b"abc"), (0, 0, b"abc"),
          (-2, 6, b"\xff\0\x83"), (7, 0, b"abc"))),
        ("queues", ((0, 0), (1, 4), (255, 5), (0, 3)),
         ((3, b""), (1, b"\xff"), (0, b"\0\xff\0"), (7, b"\x01"), (0, b""))),
        ("wrap", ((1, 5), (2, 4), (5, 0), (2, 4)),
         ((1, "abc"), (-1, "ab"), (1, ""), (-1, "abcdef"), (1, "abcdef"))),
    )
    for kind, requests, choices in options:
        yield kind, 5, (), choices
        yield kind, 5, requests, ()
        yield kind, 5, requests[:1], choices
        for rows in product(choices, repeat=4):
            yield kind, 5, requests, rows

    keys = tuple((i, i % 8) for i in range(16))
    mask = bytes(range(16))
    level = (1, 0, mask)
    shift = (-3, 9, mask)
    yield "exposure", 96, keys, (level,) * 96 + (shift,)
    yield "exposure", 10, keys, ((6, 0, mask), (-1, 0, mask)) * 5
    yield "exposure", 9, keys, tuple((-i, 3 * i, mask) for i in range(1, 201))
    yield "exposure", 8, keys, ((9, 0, mask),) + (shift,) * 200
    yield "queues", 90, keys, ((1, b""),) * 100 + ((0, mask),)
    yield "wrap", 90, ((3, 7), (20, 0)), ((1, "a"),) * 110 + ((-1, "bc"),)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            saved.append(verify(target, job))
            print(seed, name, len(job[2]), len(job[3]))
        assert jobs == target.cases(seed)

    for i, job in enumerate(extra(), 1):
        verify(target, job)
    assert all(answer == expected for answer, expected in saved)
    print("ok", len(saved), "generated and", i, "extra jobs")


if __name__ == "__main__":
    main(sys.argv[1])
