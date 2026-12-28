"""Run python3 -B check.py path/to/trial.py from any directory."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from random import Random
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(result, expected, name):
    if type(result) is not tuple or any(type(x) is not int for x in result):
        raise AssertionError((name, "expected a plain tuple of plain integers"))
    if result != expected:
        raise AssertionError((name, "ordered results differ", result[:5], expected[:5]))


def boundaries():
    yield "cost", (), (), (0, 0)
    yield "cost", (1, -1, 1), (1,), ()
    yield "cost", (2**130, 5, -(2**114)), (2**80, -5), (1, 0, 1)
    prices = (2**90,) * 2000 + tuple(range(-51, 99)) + (-(2**82),) * 1000
    for shifts in (tuple(range(2084, 1999, -1)), (2011,) * 87):
        yield "cost", prices, tuple(range(-31, 33)), shifts
    for x, weights in ((1, (255,)), (1, (255, 1)), (255, (255, 2)),
                       (255, (255, 3)), (255, (255,) * 258), (255, (255,) * 259)):
        power = weights + (0,) * max(0, 64 - len(weights))
        yield "cost", (x,) * (len(power) + 64), power, tuple(range(65))
    for high in (256, 1024, 65535, 65536, 2**95):
        wave = (-high, 0, -17, -39) * 40
        yield "cost", wave, (high, 0, 17, 39) * 16, tuple(range(96, -1, -1))
        yield "cost", wave, (0,) * 64, tuple(range(97))
    for a, b in ((1, 1), (15, 17), (16, 16), (255, 257), (256, 256)):
        yield "journey", (3,) * a, (0,) * b
    yield "journey", (0, 224, 0, 224), (31, 0, 19)
    yield "journey", tuple(range(3000, 3075)), tuple(range(1000, 1100))
    yield "journey", (900,) * 12, (312,) * 13
    for width, height, w, h in ((1, 11, 1, 5), (12, 1, 5, 1), (7, 5, 7, 5),
                               (19, 16, 3, 16), (13, 21, 13, 4), (21, 19, 1, 1),
                               (47, 9, 43, 6), (42, 10, 37, 7)):
        for low, high in ((0, 255), (255, 0), (255, 255)):
            yield "patch", width, bytes([low]) * (width * height), w, bytes([high]) * (w * h)


def random_jobs(seed):
    rng = Random(seed)
    for j in range(36):
        n = rng.randint(110, 230)
        m = rng.randint(20, n // 2)
        a = rng.choice((0, -187, 2**73, -(2**99)))
        b = rng.choice((0, -185, 2**66))
        prices = tuple(a + rng.randrange(257 if j % 3 else 1024) for _ in range(n))
        power = tuple(b + rng.randrange(256) for _ in range(m))
        starts = list(range(n - m + 1))
        rng.shuffle(starts)
        starts += starts[:7]
        yield "cost", prices, power, tuple(starts[:4] if j % 4 == 3 else starts)
        left = tuple(rng.randrange(92) for _ in range(rng.randrange(1, 120)))
        right = tuple(rng.randrange(75) for _ in range(rng.randrange(1, 180)))
        yield "journey", left, right
        width, height = rng.randrange(1, 25), rng.randrange(1, 20)
        w, h = rng.randint(1, width), rng.randint(1, height)
        yield "patch", width, rng.randbytes(width * height), w, rng.randbytes(w * h)


def main(target_path):
    target = load("trial_input", target_path)
    other = load("standalone_competitor", Path(__file__).with_name("competitor.py"))
    saved = []

    def verify(payload):
        expected = target.direct(payload)
        exact(expected, expected, "reference")
        for fn in (target.strong, target.optimized, other.competitor):
            result = fn(payload)
            exact(result, expected, fn.__name__)
        saved.append((result, expected))

    for seed in (1, 2):
        cases = target.cases(seed)
        if tuple(cases) != ("first", "second", "third", "adverse"):
            raise AssertionError("unexpected case order")
        for payload in cases.values():
            verify(payload)
        for payload in random_jobs(seed):
            verify(payload)
    for payload in boundaries():
        verify(payload)

    for result, expected in saved:
        exact(result, expected, "saved reply")
    print(len(saved), "jobs passed including all ordered outputs, types and saved replies.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/trial.py")
    main(sys.argv[1])
