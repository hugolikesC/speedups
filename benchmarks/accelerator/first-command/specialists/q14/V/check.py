"""Cross-check small orders directly and large increments by symmetry."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def result(params):
    before = params.copy()
    value = solve(params)
    assert type(value) is int and params == before
    return value


def last_kit(params):
    m = params["n"]
    pitch = params["pitch"]
    first = params["seats"] * pitch + 2 * params["fold"]
    # Reflect both row and bank. Paired rows have m-d and m+d sections,
    # costing pitch*d*d more than two rows with m sections. There are
    # m-d such pairs for each positive d. Sum (m-d)*d*d using square
    # and cube sums, with the centre diagonal already in the base cost.
    centre = m * first + pitch * (m * (m - 1) // 2)
    squares = m * (m - 1) * (2 * m - 1) // 6
    cubes = (m * (m - 1) // 2) ** 2
    return m * m * centre + pitch * (m * squares - cubes)


def main(path):
    spec = spec_from_file_location("grandstands", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    tiny = 0
    for seed in (*range(22), 76, 77, 78, 153, 154, 10**6 + 1):
        previous = 0
        for n in range(10):
            params = app.generate(seed, n)
            expected = app.direct(params)
            actual = result(params)
            assert type(expected) is int and actual == expected
            assert actual - previous == last_kit(params)
            previous = actual
            tiny += 1

    large = 0
    for seed in (0, 6, 10, 11, 76, 77, 154, 8081):
        for n in (127, 65_536, 10**9 + 7, 10**15 - 1, 10**15):
            params = app.generate(seed, n)
            previous = app.generate(seed, n - 1)
            assert result(params) - result(previous) == last_kit(params)
            large += 1
    print(tiny, "direct checks and", large, "large increments passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply workload.py as the only argument")
    main(sys.argv[1])
