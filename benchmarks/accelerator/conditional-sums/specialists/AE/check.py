"""Compare tiny locker bills and independently locate both ends on large ones."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def verify(params, expected):
    original = params.copy()
    got = solve(params)
    assert type(got) is int and got == expected, (params, got, expected)
    assert params == original


def endpoints(p, name):
    a, b, c = (p[name + suffix] for suffix in ("_a", "_b", "_c"))

    def applies(x):
        value = (a * x + b) * x + c
        return value > 0 if name == "peak" else value >= 0

    # Search both sides separately. No square roots or reflected endpoints.
    n = p["n"]
    middle = n // 2
    if n == 0 or not applies(middle):
        return 0, 0
    low, high = -1, middle
    while low + 1 < high:
        x = (low + high) // 2
        if applies(x):
            high = x
        else:
            low = x
    start = high
    low, high = middle, n
    while low + 1 < high:
        x = (low + high) // 2
        if applies(x):
            low = x
        else:
            high = x
    return start, high


def independent(p):
    first = -p["free_c"]
    result = p["rate"] * max(0, p["n"] - first)
    for name in ("busy", "peak"):
        left, right = endpoints(p, name)
        result += p[name + "_add"] * max(0, right - max(first, left))
    return result


def main(path):
    spec = spec_from_file_location("lockers", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    tiny = 0
    for seed in range(-6, 12):
        for n in range(25):
            params = app.generate(seed, n)
            expected = app.direct(params)
            assert independent(params) == expected
            verify(params, expected)
            tiny += 1

    # At five slots the scores are 0, 3, 4, 3, 0. Both cutoffs equal
    # three here. Slot one is free and slot three pays only the busy add-on.
    verify(app.generate(1, 5), 3 * 15 + 2 * 4 + 6)
    verify(app.generate(1, 3), 15)
    verify(app.generate(0, 2), 10)
    verify(app.generate(1, 2), 0)

    large = 0
    for n in (10**6, 10**9 + 1, 2**49 - 1, 2**49, 2**49 + 1,
              10**15 - 2, 10**15 - 1, 10**15):
        for seed in (*range(12), -17, 10**22 + 7):
            params = app.generate(seed, n)
            verify(params, independent(params))
            large += 1
    print(tiny, "direct comparisons and", large, "large interval checks passed")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply workload.py as the only argument")
    main(sys.argv[1])
