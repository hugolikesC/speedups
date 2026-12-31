"""Compare direct wrapping and independent polynomial extrapolation."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def _load(path):
    spec = spec_from_file_location("stock_lists", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _check(inputs, expected):
    actual = solve(*inputs)
    assert type(actual) is int and actual == expected, (inputs, actual, expected)


def check_small(app):
    rng = Random(98747)
    for _ in range(256):
        seed = rng.randrange(-10**9, 10**9)
        n = rng.randrange(25)
        inputs = app.generate(seed, n)
        _check(inputs, app.direct(*inputs))
    for seed in range(80):
        for n in (0, 1, 2, 3, 4):
            inputs = app.generate(seed, n)
            _check(inputs, app.direct(*inputs))


def check_large(app):
    # At a fixed pitch and label width the score is quadratic in the indices.
    # Three nested summations raise its degree in n to at most five.
    for seed in range(80):
        tiny = [app.generate(seed, n) for n in range(7)]
        samples = [app.direct(*inputs) for inputs in tiny]
        coefficients = []
        for _ in range(6):
            coefficients.append(samples[0])
            samples = [b - a for a, b in zip(samples, samples[1:])]
        assert samples == [0]
        for n in (10**12 + 39, 10**15):
            inputs = app.generate(seed, n)
            assert inputs[1] == tiny[0][1]
            assert inputs[0][1:] == tiny[0][0][1:] and inputs[0][0] == (n,)
            expected = sum(c * comb(n, k) for k, c in enumerate(coefficients))
            _check(inputs, expected)


if __name__ == "__main__":
    workload = _load(sys.argv[1])
    check_small(workload)
    check_large(workload)
