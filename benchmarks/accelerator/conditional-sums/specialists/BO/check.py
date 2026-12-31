"""Check the tariff against literal slots and independent monotone searches."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import eq, gt, le
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def load_application(filename):
    spec = spec_from_file_location("return_pricing", filename)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def independent(params):
    """Partition at truth changes without extracting any roots."""
    n = params["n"]
    if not n:
        return 0
    tests = []
    cuts = {0, n}
    for prefix, relation in (("pause", eq), ("tour", le), ("peak", gt)):
        a, b, c = (params[prefix + suffix] for suffix in ("_a", "_b", "_c"))

        def active(x, a=a, b=b, c=c, relation=relation):
            return relation((a * x + b) * x + c, 0)

        tests.append(active)
        # The truth set is an interval containing the nearest vertex
        # sample whenever nonempty. Search its two sides independently.
        center = min(n - 1, max(0, (-b) // (2 * a)))
        if not active(center):
            continue
        lo, hi = 0, center
        while lo < hi:
            mid = (lo + hi) // 2
            if active(mid):
                hi = mid
            else:
                lo = mid + 1
        cuts.add(lo)
        lo, hi = center, n
        while lo < hi:
            mid = (lo + hi) // 2
            if active(mid):
                lo = mid + 1
            else:
                hi = mid
        cuts.add(lo)

    closed, reserved, busy = tests

    def price(x):
        if closed(x):
            return 0
        places = params["capacity"] - (params["held"] if reserved(x) else 0)
        base = params["entry"] + (x + 1) * params["rate"]
        return places * (base + (params["premium"] if busy(x) else 0))

    points = sorted(cuts)
    total = 0
    for left, right in zip(points, points[1:]):
        count = right - left
        # Sum each affine piece from its first value and first difference.
        first = price(left)
        slope = price(left + 1) - first if count > 1 else 0
        total += count * first + count * (count - 1) // 2 * slope
    return total


def verify(app, params):
    saved = params.copy()
    result = solve(params)
    assert type(result) is int and result == independent(params), (params, result)
    assert params == saved
    if params["n"] <= 128:
        assert result == app.direct(params)
    return result


def main(filename):
    app = load_application(filename)
    count = 0
    for seed in range(-7, 9):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 13, 17, 26, 37, 59, 82, 113):
            params = app.generate(seed, n)
            total = verify(app, params)
            if n in (1, 2):
                # Only slot zero is sold, in both windows.
                assert total == (params["capacity"] - params["held"]) * (
                    params["entry"] + params["rate"] + params["premium"]
                )
            count += 1
    assert count >= 180

    # For 101 slots the percentage floors are exact. Exercise equal
    # window ends and closures immediately before, on and after each end.
    for last in (66, 72, 82):
        for after in (61, 67, 75):
            for pause in (58, 60, 61, 62, 65, 66, 67, 68, 70):
                params = app.generate(410, 101)
                params.update(tour_b=-(50 + last), tour_c=50 * last,
                              peak_b=23 + after, peak_c=-23 * after,
                              pause_b=-2 * pause, pause_c=pause * pause)
                verify(app, params)

    for n in (10**15, 10**15 - 1, 10**15 - 63, (1 << 49) + 3):
        for seed in (-218, 0, 7, 61, 4935):
            params = app.generate(seed, n)
            verify(app, params)
            # Scaling all three prices together must scale gross receipts.
            base = dict(params, entry=200, rate=200, premium=75)
            doubled = dict(params, entry=400, rate=400, premium=150)
            assert solve(doubled) == 2 * solve(base)
    print(f"Passed {count} generated comparisons, 81 boundary cases and 20 large cases")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Expected one application file")
    main(sys.argv[1])
