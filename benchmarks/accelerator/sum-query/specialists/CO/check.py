"""Compare the specialist with the supplied query and closed-form totals."""

import importlib.util
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("frame_application", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(data, expected, label):
    original = data.copy()
    answer = solve(data)
    assert type(answer) is int and answer == expected, (label, answer, expected)
    assert tuple(data) == tuple(original)
    assert all(data[name] is table for name, table in original.items())


def random_input(seed):
    rng = Random(seed)
    limits = (-1000000, -999999, -17, -2, -1, 0, 1, 4, 999999, 1000000)

    def field():
        if rng.randrange(3):
            return rng.choice(limits)
        return rng.randint(-1000000, 1000000)

    # Mix unconstrained rows, narrow key domains, exclusions and disjoint sizes.
    mode = seed % 6
    counts = (
        tuple(rng.randrange(8) for _ in range(3)),
        (rng.randint(3, 8), 2, rng.randint(5, 10)),
        (rng.randint(1, 5), rng.randint(8, 15), 3),
        (4, 6, 4),
        (6, 6, 6),
        (3, 5, 11),
    )[mode]
    keys = (field(),) if mode == 2 else (-2, -1, 0, field())
    tones = (field(),) if mode in (2, 4) else (-2, -1, 1, field())

    def table(role, length):
        result = []
        for _ in range(length):
            if result and rng.randrange(4) == 0:
                result.append(rng.choice(result))
                continue
            row = [field()] * 4 if rng.randrange(4) == 0 else [field() for _ in range(4)]
            if mode != 0:
                if role == "canvases":
                    row[2] = rng.choice(keys)
                elif role == "frames":
                    row[0] = rng.choice(keys)
                    row[1] = rng.choice(tones) if mode != 2 or rng.randrange(2) else field()
                else:
                    row[1] = rng.choice(tones) if mode != 5 else field()
            result.append(tuple(row))
        rng.shuffle(result)
        return tuple(result)

    return {name: table(name, count)
            for name, count in zip(("canvases", "frames", "trims"), counts)}


def boundaries(direct):
    # Two sizes and two trim colours give six possible coefficient pairs,
    # including the fallback for colours missing from the trim table.
    data = {
        "canvases": ((3, -9, -1, 40), (0, 7, -2, 50), (-3, 9, -1, -40)),
        "frames": ((-1, 4, 2, 7), (-2, -1, -5, 3), (-1, -2, 0, 8), (9, 4, 0, 2)),
        "trims": ((7, -1, 13, -20), (-8, -2, 1, 4), (7, -1, 13, -20)),
    }
    for name in data:
        trial = dict(data, **{name: ()})
        verify(trial, direct(trial), ("empty", name))
    for n in (1, 2, 3, 4, 23, 24, 25):
        trial = dict(data, frames=(data["frames"] * 7)[:n])
        verify(trial, direct(trial), ("frames", n))
    for n in (7, 8, 9):
        trial = dict(data, trims=(data["trims"] * 3)[:n])
        verify(trial, direct(trial), ("trims", n))
    disjoint = dict(data, frames=((11, -2, 5, 7), (12, -1, 4, 3)))
    verify(disjoint, direct(disjoint), "disjoint sizes")


def large_cases():
    # The contribution from a permitted triple is 4m in fixed amounts
    # plus four sides of length m at a negative unit price of -m.
    m, n = 1_000_000, 8192
    per_offer = 4 * m + 4 * m * m
    canvases = ((m, m, -2, m),) * n
    frames = ((-2, -1, -m, -m),) * n
    mixed = ((0, -1, m, m), (0, -2, -m, -m)) * (n // 2)
    data = dict(canvases=canvases, frames=frames, trims=mixed)
    expected = n * n * (n // 2) * per_offer
    assert expected > 2**64
    verify(data, expected, "half excluded")
    verify(dict(data, frames=frames[:-1]), n * (n - 1) * (n // 2) * per_offer,
           "smaller frame table")
    distinct = tuple((i, i, -m, -m) for i in range(n))
    verify(dict(data, trims=distinct), n**3 * per_offer, "distinct colours")
    verify(dict(data, frames=frames[:1], trims=distinct), n * n * per_offer,
           "no colour exclusions")
    verify(dict(data, frames=frames[:2], trims=distinct), 2 * n * n * per_offer,
           "filtered trim table")
    verify(dict(data, trims=((-1, -1, m, m),) * n), 0, "all excluded")
    # Each of n keys has one frame, one canvas and n - 1 eligible trims.
    # All of the price signs reverse relative to the first calculation.
    wide = dict(canvases=tuple((m, m, i, -m) for i in range(n)),
                frames=tuple((i, i, m, m) for i in reversed(range(n))),
                trims=tuple((-i, i, m, m) for i in range(n)))
    verify(wide, -n * (n - 1) * per_offer, "distinct keys and colours")
    verify(data, expected, "repeat after unrelated calls")


def main():
    application = load_application(sys.argv[1])
    for seed in (0, 1, 81, -13):
        for n in (1, 2, 7, 12, 19, 32):
            data = application.generate(seed, n)
            verify(data, application.direct(data), ("application", seed, n))
    data = application.generate(1, 196)
    verify(data, application.direct(data), "repeated application keys")
    for seed in range(360):
        data = random_input(seed)
        verify(data, application.direct(data), ("random", seed))
    boundaries(application.direct)
    large_cases()
    print("Passed 25 application, 360 random, 14 boundary and 8 large checks.")


if __name__ == "__main__":
    main()
