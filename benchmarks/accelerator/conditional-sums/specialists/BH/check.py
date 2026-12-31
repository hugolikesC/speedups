"""Cross-check the quote against direct sums and a root-free tail identity."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("backdrop_quotes", path)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def checked(p):
    before = p.copy()
    result = solve(p)
    assert type(result) is int and result >= 0
    assert p == before
    return result


def panel(p, x):
    width = p["width"] + x * p["stride"]
    height = p["height"] + x
    area = max(width * height, p["minimum_area"])
    band = p["band_a"] * x**2 + p["band_b"] * x + p["band_c"]
    rate = p["custom_price"] if band > 0 else p["stock_price"]
    tape_limit = p["width"] - p["wide_c"]
    tape = 0 if width <= tape_limit else 2 * height * p["tape_price"]
    return area * rate + tape


def large_reference(p):
    # From size 29, every generated width is at least 41 dm and every
    # height at least 44 dm. All panels then have the same pricing rules.
    # Sum their quadratic by differences using three neighbouring quotes.
    k = p["n"] - 29
    assert k >= 0
    prefix = sum(panel(p, x) for x in range(29))
    a, b, c = panel(p, 29), panel(p, 30), panel(p, 31)
    pairs = k * (k - 1) // 2
    triples = pairs * (k - 2) // 3
    return prefix + k * a + pairs * (b - a) + triples * (c - 2 * b + a)


def boundaries(app):
    # At x=3 the dimensions are 20 by 20, exactly the minimum area and
    # the narrow stock edge. At x=9 tape is still excluded. At x=10 the
    # width hits the last stock frame and also needs both taped edges.
    exact = dict(
        width=14, height=17, stride=2, minimum_area=400,
        stock_price=19, custom_price=24, tape_price=30,
        area_a=2, area_b=48, area_c=-162,
        band_a=4, band_b=-52, band_c=120,
        wide_a=0, wide_b=2, wide_c=-18,
    )
    # The stock widths 19 and 28 lie between catalogue sizes. Two stock
    # panels are billed at the minimum before one exceeds that minimum.
    between = dict(
        width=12, height=15, stride=3, minimum_area=480,
        stock_price=17, custom_price=24, tape_price=34,
        area_a=3, area_b=57, area_c=-300,
        band_a=9, band_b=-69, band_c=112,
        wide_a=0, wide_b=3, wide_c=-28,
    )
    for spec in (exact, between):
        for n in range(14):
            p = dict(spec, n=n)
            assert checked(p) == app.direct(p)
    assert checked(dict(exact, n=4)) == 3 * 400 * 24 + 400 * 19
    assert checked(dict(exact, n=10)) - checked(dict(exact, n=9)) == 32 * 26 * 19
    assert checked(dict(exact, n=11)) - checked(dict(exact, n=10)) == 34 * 27 * 19 + 54 * 30
    assert checked(dict(between, n=6)) == 3 * 480 * 24 + (2 * 480 + 540) * 17


def main(app):
    for seed in range(-16, 24):
        for n in (0, 1, 2, 3, 5, 7, 9, 12, 16, 20, 24, 28, 29, 31):
            p = app.generate(seed, n)
            total = checked(p)
            assert total == app.direct(p), (seed, n)
            assert checked(dict(p, n=n + 1)) - total == panel(p, n)
    boundaries(app)

    for seed in (-391, 0, 17, 482, 2**70 + 7):
        for n in (29, 30, 31, 97, 10**9 + 11, 10**15 - 1, 10**15):
            p = app.generate(seed, n)
            total = checked(p)
            assert total == large_reference(p)
            assert total - checked(dict(p, n=n - 1)) == panel(p, n - 1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the assigned workload as the only argument.")
    main(load_application(sys.argv[1]))
