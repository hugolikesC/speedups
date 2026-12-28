"""Compare both order planners to a piece-by-piece schedule."""

from itertools import product

from workload import cases, compute, special


def reference(row):
    _, _, order, stock, material, setup, seconds, standard, allowance, supplier = row
    used = min(order, stock)
    cut = paid = 0
    # Authorize one more quarter at a time. The last new piece determines pay.
    for q in range(allowance + 1):
        end = 60 * (standard + 15 * q)
        while cut < material and used + cut < order:
            if 60 * setup + (cut + 1) * seconds > end:
                break
            cut += 1
            paid = q
    short = order - used - cut
    late = max(0, short - supplier)
    return used, cut, paid, short - late, late


def verify(rows, expected):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    for row in rows:
        assert type(row) is tuple and len(row) == 10
        assert all(type(v) is int and 0 <= v < 2**30 for v in row)
        assert row[0] >= 1 and row[6] >= 1
    result = special(rows, ())
    assert type(result) is tuple and len(result) == len(rows) == len(expected)
    for row, plan, wanted in zip(rows, result, expected):
        for actual in (compute(row), plan):
            assert type(actual) is tuple and len(actual) == 5
            assert all(type(x) is int and x >= 0 for x in actual)
            assert actual == wanted, (row, actual, wanted)
        _, _, order, stock, blanks, setup, cycle, normal, limit, supplier = row
        used, made, quarters, bought, late = plan
        assert used + made + bought + late == order
        assert used <= stock and made <= blanks and quarters <= limit and bought <= supplier
        duration = setup * 60 + cycle * made if made else 0
        assert duration <= normal * 60 + quarters * 900
        assert not quarters or duration > normal * 60 + (quarters - 1) * 900
        if bought + late and made < blanks:
            assert 60 * setup + cycle * (made + 1) > normal * 60 + 900 * limit
    return result


def edges():
    grid = tuple((1, 0) + fields for fields in product(
        (0, 5), (0, 3, 7), (0, 4), (0, 5), (60, 300, 301), (0, 4), (0, 1), (0, 4)))
    # Exact quarter, one second over, setup-only windows and indivisible cuts.
    hand = (
        ((1, 0, 1, 0, 1, 0, 900, 0, 1, 0), (0, 1, 1, 0, 0)),
        ((1, 0, 1, 0, 1, 0, 901, 0, 2, 0), (0, 1, 2, 0, 0)),
        ((1, 0, 3, 0, 3, 20, 1, 5, 1, 2), (0, 0, 0, 2, 1)),
        ((1, 0, 3, 0, 3, 0, 5000, 150, 1, 1), (0, 1, 0, 1, 1)),
        ((1, 0, 20, 4, 12, 10, 120, 25, 1, 3), (4, 12, 1, 3, 1)),
        ((1, 0, 3, 8, 3, 10, 90, 0, 4, 2), (3, 0, 0, 0, 0)),
    )
    assert all(reference(row) == plan for row, plan in hand)
    m = 2**30 - 1
    extreme = (1, 0, m, 0, m, m, m, m, m, m)
    # A quarter contributes 900 seconds, each cut takes m seconds.
    huge_plan = (0, 900, m, m - 900, 0)
    rows = grid + tuple(row for row, _ in hand) + (extreme,)
    expected = tuple(reference(row) for row in rows[:-1]) + (huge_plan,)
    verify(rows, expected)
    print(len(rows), "independent boundary checks passed")


def paired(seed):
    data = cases(seed)
    assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
    assert data == cases(seed)
    answers = []
    for payload in data.values():
        assert type(payload) is tuple and len(payload) == 2
        rows, requests = payload
        assert type(requests) is tuple and requests == ()
        expected = tuple(reference(row) for row in rows)
        plans = verify(rows, expected)
        assert any(p[0] == row[2] for p, row in zip(plans, rows))
        assert any(p[1] and not p[2] for p in plans)
        assert all(any(p[j] for p in plans) for j in (2, 3, 4))
        answers.append(plans)
    ordinary, adverse = (job[0] for job in data.values())
    assert len(ordinary) == len(adverse) == 240
    for i, (a, b) in enumerate(zip(ordinary, adverse)):
        assert a[:2] == (i // 8 + 1, i % 8) == b[:2]
        assert a[3:] == b[3:]
        if a[0] in (21, 22, 23, 27, 28, 29, 30):
            assert b[2] > a[2]
        else:
            assert a == b and answers[0][i] == answers[1][i]
    print("Seed", seed, "passed both schedules with exact ordered answers")
    return answers


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    edges()
    first, second = paired(1), paired(2)
    assert all(x != y for x, y in zip(first, second))
