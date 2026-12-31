"""Compare the specialist with the literal sum and a clipped-root oracle."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def band(p, constant):
    # Return the count and sum of all integer row indices between the roots.
    a, b, c = p["quad"], p["linear"], p[constant]
    root = isqrt(b * b - 4 * a * c)
    first = max(0, -((b + root) // (2 * a)))
    last = min(p["n"] - 1, (root - b) // (2 * a))
    if first > last:
        return 0, 0
    assert (a * first + b) * first + c <= 0
    assert (a * last + b) * last + c <= 0
    if first > 0:
        x = first - 1
        assert (a * x + b) * x + c > 0
    if last + 1 < p["n"]:
        x = last + 1
        assert (a * x + b) * x + c > 0
    count = last - first + 1
    return count, count * (first + last) // 2


def verify(params):
    saved = params.copy()
    outer, rows = band(params, "short_c")
    inner, _ = band(params, "long_c")
    short_only = outer - inner
    widths = params["unit"] * (3 * short_only + 4 * inner)
    expected = 2 * (outer * params["origin"] + params["drift"] * rows + widths)
    actual = solve(params)
    assert type(actual) is int and actual == expected and actual % 2 == 0
    assert params == saved
    return actual


def check_generated(app):
    # Only the supplied direct reference scans rows. Every such call is
    # capped by these fixed tiny sizes, independent of the large tests.
    for seed in range(72):
        for size in (0, 1, 7, 8, 9, 23, 37, 51):
            params = app.generate(seed, size)
            assert params["n"] == size <= 51
            assert verify(params) == app.direct(params)
    for seed in (0, 1, -3, 3007, 2**151 + 29):
        for size in (101, 5009, 10**8 + 17, 2**49 - 1, 10**15 - 1, 10**15):
            verify(app.generate(seed, size))


def check_scales():
    # The four scale choices can coincide after rounding. Exercise every
    # residue modulo 100 at both ends of the allowed input sizes.
    for residue in range(100):
        for n in (residue, 10**15 - residue):
            for scale in (6, 7, 8, 9):
                k = max(1, n * scale // 100)
                for location in range(46, 55):
                    center = n * location // 100
                    p = {
                        "n": n, "origin": 7000, "unit": 1150, "drift": 1,
                        "quad": 1, "linear": -2 * center,
                        "short_c": center**2 - (4 * k)**2,
                        "long_c": center**2 - (3 * k)**2,
                    }
                    base = verify(p)
                    # Raising the origin by one adds a round trip per cut.
                    count, rows = band(p, "short_c")
                    assert solve(dict(p, origin=7001)) - base == 2 * count
                    assert solve(dict(p, drift=4)) - base == 6 * rows


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Expected the path to workload.py")
    path = Path(sys.argv[1]).resolve(strict=True)
    if path.name != "workload.py":
        raise SystemExit("Expected workload.py")
    sys.path.insert(0, str(path.parent))
    import workload

    assert Path(workload.__file__).resolve() == path
    check_generated(workload)
    check_scales()


if __name__ == "__main__":
    main()
