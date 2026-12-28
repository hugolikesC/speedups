"""Bounded differential checks. Supply the two reviewed source files in order."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def reference(job):
    kind, cap, requests, rows = job
    result = []
    for key, x in requests:
        for row in rows:
            if kind == "exposure":
                bias, scale, mask = row
                whole, frac = divmod(scale * mask[key], 255)
                delta = bias + whole + (frac >= 128)
            elif kind == "queues":
                service, data = row
                delta = sum(code == key for code in data) - service
            else:
                sign, text = row
                whole, rem = divmod(len(text), key)
                delta = sign * (whole + (rem > 0))
            x = min(cap, max(0, x + delta))
        result.append(x)
    return tuple(result)


def small_jobs():
    mask = bytes((0, 127, 128, 255))
    choices = {
        "exposure": ((0, 0, mask), (3, 0, mask), (-3, 0, mask),
                     (-2, 4, mask), (-1, 1, mask)),
        "queues": ((0, b""), (4, b""), (0, b"\x00\xff\xff"),
                   (1, b"\x00\x00"), (2, b"\xff\xff\xff")),
        "wrap": ((1, ""), (1, "x"), (-1, "w"), (1, "abcde"), (-1, "abcd")),
    }
    for kind, alphabet in choices.items():
        keys = {"exposure": (3, 1, 0, 2), "queues": (0, 255, 7),
                "wrap": (5, 1, 2)}[kind]
        yield kind, 1, (), alphabet
        yield kind, 1, ((keys[0], 1),), ()
        for cap in (1, 2, 4):
            requests = tuple((k, x) for x in range(cap + 1) for k in keys)
            for count in range(4):
                for rows in product(alphabet, repeat=count):
                    yield kind, cap, requests, rows


def edges():
    big = (1 << 100) + 17
    mask = bytes((0, 127, 255, 128))
    for kind, requests, rows in (
        ("exposure", ((2, big), (1, 0), (1, big), (3, 1)),
         ((-big, 2 * big, mask), (-1, 1, mask), (0, 1, mask))),
        ("queues", ((255, 0), (0, big), (255, big)),
         ((big + 1, b"\xff"), (0, b"\x00\xff\xff"))),
        ("wrap", ((big, 0), (1, big), (2, 1), (big, big)),
         ((-1, ""), (1, "hello"), (-1, "x"))),
    ):
        yield kind, big, requests, rows
        for request in requests:
            yield kind, big, (request,), rows

    # Late proofs, different starts of one key on either side of discovery.
    requests = ((0, 0), (2, 71), (1, 17), (0, 71), (2, 71))
    for sign in (1, -1):
        burst = ((3 * sign, 0, mask), (-sign, 0, mask)) * 70
        yield "exposure", 71, requests, burst
        for length in (1, 8, 9, 16):
            yield "exposure", 71, requests, burst + ((-2, 4, mask),) * length
    yield "queues", 71, requests, ((1, b""),) * 90 + ((1, b"\x00\x00"),) * 4
    widths = ((1, 0), (5, 71), (1, 71), (12, 0))
    for sign in (1, -1):
        yield "wrap", 71, widths, ((sign, "x"),) * 90 + ((-sign, "xx"),) * 3
        yield "wrap", 5, ((1, 5), (2, 0)), (
            (sign, "x" * 10), (-sign, "xxx"), (sign, "x"))

    # The shared proof succeeds in the first probe with a longer residual tail.
    many = tuple((k % 4, k) for k in range(20))
    yield "exposure", 20, many, ((20, 0, mask),) + ((-1, 2, mask),) * 11
    yield "queues", 20, many, ((20, b""),) + ((1, b"\x00\x00"),) * 15
    yield "wrap", 20, ((1, 0), (4, 20), (4, 0), (3, 3)), (
        ((1, "x" * 80),) + ((-1, "xx"), (1, "x")) * 6)

    # A compact palette, then too many pairs for the table budget.
    pixels = tuple((k, k * 3) for k in range(32))
    strip = bytes(range(0, 256, 8))
    yield "exposure", 120, pixels, ((-4, 8, strip), (-40, 80, strip)) * 48
    yield "exposure", 120, pixels, tuple((-k, 2*k, strip) for k in range(1, 97))

    # Unfavourable input. All keys remain live and all parameter pairs differ.
    yield "exposure", big, pixels, tuple(
        (-k, 2*k+1, strip) for k in range(1, 130))

    # Paying before a long count can prove a reset before, at, or after
    # the current frontier. Also force large strings into a short tail.
    drain = ((10001, b"\x02" * 10000),) + ((1, b""),) * 29
    for req in (((0, 7), (1, 10), (2, 30)), ((2, 0),)):
        for tail in ((), ((0, b"\x01\x01\x02"),),
                     ((0, b"\x01"), (0, b"\x02" * 4096), (1, b"\x01"))):
            yield "queues", 30, req, drain + tail
    yield "queues", 30, requests[:3], ((30, b""), (0, b"\x02" * 1024),
                                       (30, b"\x00" * 60))


def varied_jobs(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    for _ in range(12):
        cap = 2 + pick(100)
        req = tuple((pick(6), pick(cap + 1)) for _ in range(1 + pick(11)))
        n = 15 + pick(89)
        yield "queues", cap, req, tuple(
            (pick(28), bytes(pick(8) for _ in range(pick(180)))) for _ in range(n))
        yield "exposure", cap, req, tuple(
            (pick(35) - 24, pick(30), bytes(pick(256) for _ in range(6)))
            for _ in range(n))
        widths = tuple((2 * k + 1, x) for k, x in req)
        yield "wrap", cap, widths, tuple(
            (2 * pick(2) - 1, "x" * pick(24)) for _ in range(n))


def split_jobs():
    requests = tuple((k, k) for k in range(6))
    yield ("exposure", 9, requests, ((-9, 18, b"\xff\x00" * 3),) * 96), (1,) * 6
    arrivals = bytes((0, 2, 4)) * 18
    yield ("queues", 9, requests, ((9, arrivals),) * 96), (1,) * 6
    widths = tuple((k, i) for i, k in enumerate((1, 5, 6, 7, 8, 9)))
    moves = ((1, "abcde"), (-1, "x"), (-1, "x")) * 32
    yield ("wrap", 6, widths, moves), (6, 14, 14, 14, 14, 14)


def check_depths(job, expected):
    # Read each suffix forward from both endpoints to locate the first loss
    # of dependence on the initial state. Also exclude a shared checkpoint.
    kind, cap, requests, rows = job
    n = len(rows)
    for (key, _), depth in zip(requests, expected):
        for d in range(1, depth + 1):
            lo, hi = reference((kind, cap, ((key, 0), (key, cap)), rows[-d:]))
            assert (lo == hi) == (d == depth)
    widths = min(requests)[0], max(requests)[0]
    assert improved._probe(kind, cap, rows, widths, (n, 0, 0, n, n), n) == (0, None, None)
    bounds = min(n, 4 * len(requests) + sum(expected[:-1]))
    print(kind, "derived row counts", bounds, "bounds", sum(expected),
          "exact versus", n * len(requests), "direct")


def main(args):
    if len(args) != 2:
        raise SystemExit("Expected the original and competing Python sources")
    trial = load("original", args[0])
    rival = load("rival", args[1])
    methods = (trial.direct, trial.strong, trial.optimized,
               rival.competitor, improved.improved)
    saved = []
    failures = []

    def verify(name, job):
        expected = reference(job)
        for method in methods:
            try:
                answer = method(job)
                if (type(answer) is not tuple or any(type(x) is not int for x in answer)
                        or answer != expected):
                    failures.append((name, method.__name__, expected, answer))
                else:
                    saved.append((answer, expected))
            except Exception as exc:
                failures.append((name, method.__name__, repr(exc)))

    for seed in (1, 2):
        cases = trial.cases(seed)
        assert len(cases) == 4
        for name, job in cases.items():
            verify((seed, name), job)
        for i, job in enumerate(varied_jobs(seed)):
            verify(("varied", seed, i), job)
    for name, jobs in (("short", small_jobs()), ("edges", edges())):
        count = 0
        for count, job in enumerate(jobs, 1):
            verify((name, count), job)
        print(name, count)
    for job, depths in split_jobs():
        verify(("split", job[0]), job)
        check_depths(job, depths)
    scales = (*range(65), 255, 256, 10**25)
    for scale in scales:
        assert improved._table(-17, scale) == tuple(
            -17 + (i * scale + 127) // 255 for i in range(256))
    assert all(answer == expected for answer, expected in saved)
    if failures:
        for failure in failures[:10]:
            print(failure)
        raise AssertionError(f"{len(failures)} mismatches")
    print(len(saved) // len(methods), "jobs", len(saved), "saved replies",
          len(scales) * 256, "table entries checked")


if __name__ == "__main__":
    main(sys.argv[1:])
