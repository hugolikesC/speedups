"""Compare tiny direct sums and independent transition searches."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def _active(params, name, frame):
    value = (params[name + "a"] * frame + params[name + "b"]) * frame + params[name + "c"]
    return value > 0 if name in "pr" else value <= 0


def _sweep(params):
    """Find every change by bisection, then evaluate the cached area per run."""
    n = params["n"]
    if not n:
        return 0
    cuts = {0, n}
    for name in "pqrs":
        peak = -params[name + "b"] // (2 * params[name + "a"])
        assert 0 <= peak < n
        if not _active(params, name, peak):
            continue
        outside, inside = -1, peak
        while inside - outside > 1:
            mid = (outside + inside) // 2
            if _active(params, name, mid):
                inside = mid
            else:
                outside = mid
        cuts.add(inside)
        inside, outside = peak, n
        while outside - inside > 1:
            mid = (outside + inside) // 2
            if _active(params, name, mid):
                inside = mid
            else:
                outside = mid
        cuts.add(outside)

    width, height = params["width"], params["height"]
    total = 0
    points = sorted(cuts)
    for left, right in zip(points, points[1:]):
        w, h = width, height
        if _active(params, "p", left):
            w -= params["pan"]
        if _active(params, "q", left):
            w -= params["pan_extra"]
        if _active(params, "r", left):
            h -= params["lift"]
        if _active(params, "s", left):
            h -= params["lift_extra"]
        total += (right - left) * (width * height - w * h)
    return total


def _curves(n, horizontal, vertical):
    p = dict(width=1920, height=1080, pan=3, pan_extra=7, lift=2, lift_extra=5, n=n)
    for base, extra, curve in (("p", "q", horizontal), ("r", "s", vertical)):
        lo, hi, threshold = curve
        assert 0 <= lo <= hi < n and threshold > 0
        p[base + "a"], p[base + "b"], p[base + "c"] = -1, lo + hi, -lo * hi
        p[extra + "a"], p[extra + "b"], p[extra + "c"] = 1, -lo - hi, lo * hi + threshold
    return p


def _check(params, direct):
    original = params.copy()
    actual = solve(params)
    assert params == original and type(actual) is int
    counted = _sweep(params)
    assert actual == counted, (params, actual, counted)
    if params["n"] <= 128:
        expected = direct(params)
        assert type(expected) is int and expected == actual, (params, expected, actual)


def main():
    assert len(sys.argv) == 2
    source = Path(sys.argv[1]).resolve()
    assert source.name == "workload.py"
    sys.path.insert(0, str(source.parent))
    import workload
    assert Path(workload.__file__).resolve() == source

    for seed in range(32):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 17, 24, 39, 64, 97, 128):
            _check(workload.generate(seed, n), workload.direct)
        for n in (2**31 + 1, 10**12 - 1, 10**15 - 1, 10**15):
            _check(workload.generate(seed, n), workload.direct)

    # Both axes can be empty, nested, disjoint, touching or coincident.
    # Include even and odd centers with exact threshold ties and misses.
    windows = ((0, 0, 1), (0, 1, 1), (0, 2, 1), (0, 5, 6), (1, 5, 4),
               (0, 10, 16), (3, 11, 17), (5, 12, 1), (10, 14, 3), (12, 15, 2))
    for horizontal in windows:
        for vertical in windows:
            _check(_curves(16, horizontal, vertical), workload.direct)

    # A one-unit change around a huge perfect square can move both endpoints.
    unit = 10**14
    threshold = 4 * unit * unit
    for shift in (-1, 0, 1):
        x = (unit, 6 * unit, threshold + shift)
        y = (3 * unit, 8 * unit + 1, threshold)
        _check(_curves(10**15, x, y), workload.direct)


if __name__ == "__main__":
    main()
