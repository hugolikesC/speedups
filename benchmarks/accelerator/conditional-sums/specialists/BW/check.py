"""Check small layouts directly and large layouts by monotone searches."""

import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def evaluate(curve, x):
    a, b, c = curve
    return (a * x + b) * x + c


def by_sign(params):
    """Split at sign transitions without taking square roots."""
    n = params["n"]
    curves = [tuple(params[name + "_" + field] for field in "abc")
              for name in ("plaza", "stage", "gate")]
    cuts = {0, n}
    for curve in curves:
        a, b, _ = curve
        # On each side of the vertex the sequence is monotone. Locate
        # transitions for both comparisons to isolate zeros as well.
        split = min(n, max(0, (-b) // (2 * a) + 1))
        cuts.add(split)
        for start, stop in ((0, split), (split, n)):
            if stop - start < 2:
                continue
            for threshold in (0, 1):
                initial = evaluate(curve, start) < threshold
                low, high = start, stop
                while high - low > 1:
                    mid = (low + high) // 2
                    if (evaluate(curve, mid) < threshold) == initial:
                        low = mid
                    else:
                        high = mid
                cuts.add(high)

    edges = sorted(cuts)
    total = 0
    for start, stop in zip(edges, edges[1:]):
        plaza, stage, gate = (evaluate(curve, start) for curve in curves)
        permits = params["plaza"] if plaza <= 0 else params["street"]
        if stage <= 0:
            permits *= 2
        if gate == 0:
            permits += params["carts"]
        total += permits * (stop - start)
    return total


def verify(app, params, *, small):
    original = params.copy()
    result = solve(params)
    assert type(result) is int and params == original
    assert result == by_sign(params), params
    if small:
        assert 0 <= params["n"] <= 101
        assert result == app.direct(params), params
    return result


def rims(k, nested):
    # Both horizontal radii are integral by the 7-24-25 and 8-15-17
    # triangles. Scaling the site keeps all four boundary ties exact.
    p, s = (45 * k, 54 * k) if nested else (40 * k, 60 * k)
    return {
        "n": 100 * k + 1, "street": 2, "plaza": 5, "carts": 4,
        "plaza_a": 1, "plaza_b": -2 * p, "plaza_c": p * p - (24 * k)**2,
        "stage_a": -1, "stage_b": 2 * s, "stage_c": (15 * k)**2 - s * s,
        "gate_a": 1, "gate_b": -100 * k, "gate_c": 475 * k * k,
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Supply the application workload.py as the only argument")
    spec = importlib.util.spec_from_file_location("fair_workload", sys.argv[1])
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    small_sizes = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 16, 19,
                   20, 24, 25, 31, 47, 64, 99, 100, 101)
    seeds = (0, 1, -2, 3, 19, 77, 103, 509, 817, 2003, 9377, 2**83 + 1)
    for seed in seeds:
        for n in small_sizes:
            params = app.generate(seed, n)
            answer = verify(app, params, small=True)
            if n == 0:
                assert answer == 0
            if n == 1:
                assert answer == 2 * params["plaza"] + params["carts"]
        for n in (10007, 2**40 + 3, 10**15 - 1, 10**15):
            params = app.generate(seed, n)
            verify(app, params, small=False)

    for k in (1, 10**8, (10**15 - 1) // 100):
        # The stage covers 30k-1 sections. In the crossing layout 19k
        # are in the plaza. In the nested layout all of them are.
        assert verify(app, rims(k, False), small=k == 1) == 571 * k + 20
        assert verify(app, rims(k, True), small=k == 1) == 538 * k + 23
    print("Verified", len(seeds) * len(small_sizes), "tiny layouts,",
          4 * len(seeds), "large layouts and six exact rim cases")


if __name__ == "__main__":
    main()
