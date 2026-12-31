"""Check the specialist against enumeration and two independent large oracles."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_workload(path):
    spec = spec_from_file_location("gear_workload", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extrapolate(workload, seed, n, expr):
    # A degree-two summand over three affine ranges has degree at most
    # five in their common size. Check two samples beyond the six needed.
    samples = []
    for size in range(8):
        bounds, small_expr = workload.generate(seed, size)
        assert small_expr == expr
        samples.append(workload.direct(bounds, small_expr))
    answer = 0
    for order in range(6):
        answer += samples[0] * comb(n, order)
        samples = [b - a for a, b in zip(samples, samples[1:])]
    assert samples == [0, 0]
    return answer


def concatenate(a, b):
    # Each block records its length, sum of local positions and gap sum.
    # Shift every position of b past a before accounting for crossing pairs.
    length, positions, gaps = a
    count, offsets, spread = b
    shifted = offsets + count * length
    crossing = length * shifted - count * positions
    return length + count, positions + shifted, gaps + spread + crossing


def by_blocks(bounds, expr):
    summary = (0, 0, 0)
    for digit in bin(bounds[1][0])[2:]:
        summary = concatenate(summary, summary)
        if digit == "1":
            summary = concatenate(summary, (1, 0, 0))
    count, positions, gaps = summary
    assert count == bounds[0][0]
    _, (_, wheel, (_, rpm, (_, increment, _))), (_, pitch, _) = expr
    turns = rpm * count + increment * positions
    return turns * gaps * pitch * wheel


def check(workload):
    rng = Random(42197)
    for trial in range(256):
        seed = rng.randrange(-10**9, 10**9)
        n = trial if trial < 2 else rng.randrange(18)
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (n, 0), (0, 0, 1))
        want = workload.direct(bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int and got == want == by_blocks(bounds, expr), (seed, n)

    for seed, n in ((2, 10**12), (47, 10**12 - 1), (-613, 10**15)):
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (n, 0), (0, 0, 1))
        via_samples = extrapolate(workload, seed, n, expr)
        via_blocks = by_blocks(bounds, expr)
        got = solve(bounds, expr)
        assert type(got) is int and got == via_samples == via_blocks, (seed, n)


if __name__ == "__main__":
    check(load_workload(sys.argv[1]))
