"""Differential and boundary checks for the workshop allowance."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def polynomial(p, name, x):
    return (p[name + "_a"] * x + p[name + "_b"]) * x + p[name + "_c"]


def monthly(p, x):
    rate = p["heavy"] if polynomial(p, "wear", x) >= 0 else p["light"]
    fixed = p["backed"] if polynomial(p, "age", x) < 0 else p["full"]
    aid = p["credit"] if polynomial(p, "aid", x) <= 0 else 0
    return (p["batches"] + p["growth"] * x) * rate + fixed - aid


def boundary(left, right, test):
    while left < right:
        mid = (left + right) // 2
        if test(mid):
            right = mid
        else:
            left = mid + 1
    return left


def by_intervals(p):
    # Search each monotone half of the credit predicate separately.
    n = p["n"]
    pivot = min(n, (-p["aid_b"]) // 2 + 1)
    cuts = sorted({
        0, n,
        boundary(0, n, lambda x: polynomial(p, "wear", x) >= 0),
        boundary(0, n, lambda x: polynomial(p, "age", x) >= 0),
        boundary(0, pivot, lambda x: polynomial(p, "aid", x) <= 0),
        boundary(pivot, n, lambda x: polynomial(p, "aid", x) > 0),
    })
    # Contributions vary linearly between successive changes of policy.
    return sum((r - l) * (monthly(p, l) + monthly(p, r - 1)) // 2
               for l, r in zip(cuts, cuts[1:]))


def check_one(app, p):
    before = p.copy()
    actual = solve(p)
    assert type(actual) is int and p == before
    n = p["n"]
    if n <= 160:
        assert actual == app.direct(p), p
    assert actual == by_intervals(p), p
    if n:
        assert actual - solve(dict(p, n=n - 1)) == monthly(p, n - 1), p
    return actual


def check(app):
    seeds = (-90, -1, 0, 1, 2, 3, 7, 14, 21, 56, 333, 2**55 + 1)
    short = (0, 1, 5, 6, 7, 11, 12, 16, 17, 18, 19, 21,
             27, 29, 30, 31, 35, 36, 37, 65, 100, 145)
    for seed in seeds:
        for n in short + (10**12 + 7, 10**15 - 1, 10**15):
            check_one(app, app.generate(seed, n))

    # All three predicates reach zero at month 25. This is also the
    # last credit month, so omitting either endpoint changes the answer.
    tie = dict(batches=700, growth=9, wear_a=9, wear_b=1391, wear_c=-40400,
               light=3, heavy=8, age_a=0, age_b=1, age_c=-25,
               backed=8000, full=10000, aid_a=1, aid_b=-40, aid_c=375,
               credit=1500)
    for n, expected in ((15, 154335), (16, 163340), (25, 245600),
                        (26, 261500), (27, 278972)):
        assert check_one(app, dict(tie, n=n)) == expected
    for limit in (20199, 20201):
        for n in (24, 25, 26, 27, 10**15):
            check_one(app, dict(tie, n=n, wear_c=-2 * limit))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the path to workload.py")
    spec = spec_from_file_location("workshop", sys.argv[1])
    application = module_from_spec(spec)
    spec.loader.exec_module(application)
    check(application)
