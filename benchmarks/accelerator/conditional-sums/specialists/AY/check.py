"""Validate the closed form by splitting the lane at predicate changes."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import eq, ge, gt, lt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def application(path):
    spec = spec_from_file_location("orchard_workload", path)
    app = module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def reference(p):
    n = p["n"]
    cuts = {0, n}
    conditions = (("gap", eq), ("band", ge), ("yard", lt), ("gate", gt))
    for name, relation in conditions:
        a, b, c = p[name + "_a"], p[name + "_b"], p[name + "_c"]

        def active(x):
            return relation((a*x + b)*x + c, 0)

        # On either side of the vertex each truth test is monotone.
        # The gap's only equality is at the vertex itself.
        split = min(n, max(0, (-b) // (2*a) + 1)) if a else 0
        cuts.add(split)
        for left, right in ((0, split), (split, n)):
            if right - left < 2:
                continue
            first = active(left)
            last = right - 1
            if active(last) == first:
                continue
            while last - left > 1:
                mid = (left + last) // 2
                if active(mid) == first:
                    left = mid
                else:
                    last = mid
            cuts.add(last)

    def bill(x):
        def polynomial(name):
            return (p[name + "_a"] * x + p[name + "_b"]) * x + p[name + "_c"]
        if polynomial("gap") == 0:
            return 0
        boxes = p["normal"] if polynomial("band") < 0 else p["heavy"]
        delivery = p["truck"] if polynomial("yard") >= 0 else p["cart"]
        visit = 0 if polynomial("gate") <= 0 else p["dispatch"] + p["travel"] * x
        return boxes * (p["packing"] + delivery) + visit

    # All branches are fixed between consecutive cuts. Each segment has
    # an affine bill, so its endpoints determine the whole sum.
    boundaries = sorted(cuts)
    return sum((bill(a) + bill(b - 1)) * (b - a) // 2
               for a, b in zip(boundaries, boundaries[1:]))


def check(p):
    original = p.copy()
    value = solve(p)
    assert type(value) is int and p == original
    assert value == reference(p), (p, value)
    return value


def check_generated(app):
    sizes = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20, 25, 33, 48, 64)
    for seed in range(-8, 12):
        for n in sizes:
            params = app.generate(seed, n)
            assert check(params) == app.direct(params), (seed, n)
        for n in (101, 10**9 + 7, 10**15 - 1, 10**15):
            params = app.generate(seed, n)
            assert check(params) == solve(dict(reversed(tuple(params.items()))))


def check_ties(app):
    # The aisle is at 40 percent, with a 20 to 60 percent heavy band.
    # The yard geometry is a scaled 3-4-5 triangle. The two plots at
    # horizontal distance 4*k must pay the truck rate.
    for k in (1, 4, (10**15 - 1) // 25):
        p = dict(n=25*k + 1,
                 gap_a=1, gap_b=-20*k, gap_c=100*k*k,
                 band_a=-1, band_b=20*k, band_c=-75*k*k,
                 yard_a=1, yard_b=-20*k, yard_c=84*k*k,
                 gate_a=0, gate_b=1, gate_c=-20*k,
                 normal=20, heavy=35, packing=50, cart=10, truck=30,
                 dispatch=300, travel=2)
        cart_plots = 8*k - 2
        heavy_truck = 10*k - cart_plots
        truck_boxes = 15*k*20 + heavy_truck*35
        charges = truck_boxes*80 + cart_plots*35*60
        distant = 5*k*300 + 5*k*(45*k + 1)
        assert check(p) == charges + distant
        if k == 1:
            assert app.direct(p) == 49530
        # A cent more on the cart rate affects exactly the cart cartons.
        assert solve(dict(p, cart=11)) - solve(p) == cart_plots * 35


def check_overlap(app):
    # With reach 23 and offset 4, exactly 22 plots on either side use
    # the cart. Cover crossing the left, right, both and neither band end.
    for first, last, aisle, high in ((26, 69, 32, 28), (12, 58, 47, 33),
                                     (26, 58, 40, 32), (12, 69, 40, 44)):
        p = app.generate(41, 101)
        p.update(gap_b=-2*aisle, gap_c=aisle**2, band_b=first+last,
                 band_c=-first*last, yard_b=-2*aisle,
                 yard_c=aisle**2 + 4**2 - 23**2, cart=10)
        expected = high * p["heavy"] + (44-high) * p["normal"]
        assert check(dict(p, cart=11)) - check(p) == expected


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the workload module as the only argument")
    app = application(sys.argv[1])
    check_generated(app)
    check_ties(app)
    check_overlap(app)
