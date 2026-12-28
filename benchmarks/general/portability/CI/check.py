"""Full line-by-line checks against an exact rational pricing reference."""

from fractions import Fraction
from itertools import product

from workload import cases, compute, special


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def nearest(amount):
    return int(amount + Fraction(1, 2))


def reference(row):
    _, _, _, qty, unit, kind, value, by_unit, rate, included = row
    listed = unit * qty
    if kind == 0:
        after = listed
    elif kind == 1:
        share = Fraction(value, 10000)
        groups = qty if by_unit else 1
        after = listed - groups * nearest(share * (listed // groups))
    elif kind == 2:
        after = max(0, listed - value)
    else:
        after = sum(unit for j in range(1, qty + 1) if j % value)
    factor = 1 + Fraction(rate, 10000)
    if included:
        due = after
        tax = nearest(due - due / factor)
    else:
        due = nearest(after * factor)
        tax = due - after
    return listed, listed - after, due - tax, tax, due


def verify(rows, requests):
    require(type(rows) is tuple and 128 <= len(rows) <= 768, "batch size")
    require(type(requests) is tuple and not requests, "unexpected requests")
    for row in rows:
        require(type(row) is tuple and len(row) == 10, "row shape")
        require(all(type(v) is int and 0 <= v < 2**30 for v in row), "row type")
        _, _, _, qty, unit, kind, value, by_unit, rate, included = row
        require(1 <= qty <= 500 and unit <= 1000000, "quantity or price")
        require(0 <= kind <= 3 and value <= (0, 10000, 500000000, 500)[kind]
                and (kind != 3 or value >= 2), "offer")
        require(by_unit in (0, 1) and included in (0, 1) and rate <= 10000, "settings")
    want = tuple(map(reference, rows))
    for answers in (tuple(map(compute, rows)), special(rows, requests)):
        require(type(answers) is tuple and len(answers) == len(rows), "answer batch")
        for pos, (got, expected) in enumerate(zip(answers, want)):
            require(type(got) is tuple and len(got) == 5
                    and all(type(a) is int for a in got), ("answer type", pos))
            require(got == expected, (pos, got, expected))
    return want


def edges():
    prices = ((1, 0), (1, 1), (3, 1), (2, 999), (5, 1234), (500, 1000000))
    offers = ((0, 0), (1, 0), (1, 5000), (1, 10000),
              (2, 500000000), (2, 1), (3, 3), (3, 500))
    settings = product(prices, offers, (0, 1), (0, 825, 5000, 10000), (0, 1))
    return tuple((0, i, 1, qty, unit, kind, value, scope, rate, included)
                 for i, ((qty, unit), (kind, value), scope, rate, included)
                 in enumerate(settings))


def main():
    previous = {}
    for seed in (1, 2):
        inputs = cases(seed)
        require(type(inputs) is dict and tuple(inputs) == ("ordinary", "adverse"), "keys")
        require(inputs == cases(seed), "repeatability")
        for name, pair in inputs.items():
            require(type(pair) is tuple and len(pair) == 2, "payload")
            rows, requests = pair
            want = verify(rows, requests)
            require({r[5] for r in rows} == {0, 1, 2, 3}, "offer coverage")
            require(len({r[7:] for r in rows}) == 16, "profile coverage")
            require(previous.get(name) != want, "seed variation")
            previous[name] = want
            require(special(rows[::-1], ()) == want[::-1], "reverse order")
            print(seed, name, len(rows), "lines")
    extra = edges()
    verify(extra, ())
    require(compute((0, 0, 1, 3, 1, 1, 5000, 0, 0, 0)) == (3, 2, 1, 0, 1),
            "line rounding")
    require(compute((0, 0, 1, 3, 1, 1, 5000, 1, 0, 0)) == (3, 3, 0, 0, 0),
            "unit rounding")
    require(compute((0, 0, 1, 1, 1, 0, 0, 0, 10000, 1)) == (1, 0, 0, 1, 1),
            "included half cent")
    print(len(extra), "boundary lines and three rounding examples passed")


if __name__ == "__main__":
    main()
