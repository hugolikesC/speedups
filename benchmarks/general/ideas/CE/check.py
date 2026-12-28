"""Enumerate small query histories, all caps and every offline prefix length."""

from itertools import product

from experiment import TwoTouch, _Meter, direct


def _case(rows, limit, queries):
    meter = _Meter(lambda x: x)
    tree = TwoTouch(rows, meter.key, limit)
    tree.table = meter
    expected = tuple(direct(rows, lambda y: y, x) for x in queries)
    got = tuple(tree.find(x) for x in queries)
    assert got == expected and all(type(i) is int for i in got)

    depths = [i + 1 if i >= 0 else len(rows) for i in expected]
    clipped = sorted((min(d, limit) for d in depths), reverse=True)
    a, b = (clipped + [0, 0])[:2]
    tail = sum(depths) - sum(clipped)
    assert (tree.seen, tree.ready) == (a, b)
    assert meter == {x: rows.index(x) for x in rows[:b]}
    assert meter.visits == a + b + tail and meter.updates == b
    q = len(queries)
    assert meter.probes == (max(0, q - 2) if limit else 0)

    cost = meter.visits + meter.updates + meter.probes
    optimum = sum(depths)
    if limit and q >= 2:
        indexed = min(2 * m + q + sum(max(d - m, 0) for d in depths)
                      for m in range(1, limit + 1))
        assert indexed == a + b + q + tail
        optimum = min(optimum, indexed)
        assert sum(depths) - cost == sum(y - 1 for y in clipped[2:]) - b
    assert cost <= optimum + b and 2 * cost <= 3 * optimum


def check():
    count = 0
    for rows in ((), (0,), (0, 1, 2, 3), (None, 0, None, 1), (2, 2, 2)):
        choices = tuple(dict.fromkeys(rows + (-1,)))
        for q in range(6):
            for queries in product(choices, repeat=q):
                for limit in range(len(rows) + 1):
                    _case(rows, limit, queries)
                    count += 1
    print(f"Passed {count} history and cap combinations.")


if __name__ == "__main__":
    check()
