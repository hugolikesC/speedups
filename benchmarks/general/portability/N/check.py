"""Run python3 -B check.py from this directory."""

import workload


def reference(rows, requests):
    """Read each requested stop and price separately, then scan the raw log."""
    answers = []
    for wanted in requests:
        stop, price = divmod(wanted, 10000)
        for i, row in enumerate(rows):
            if row[1] == stop and row[3] + row[4] == price + row[5]:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows)*len(requests) <= 120000
    assert all(type(q) is int and -(1 << 30) <= q < 1 << 30 for q in requests)
    assert 1 < len(set(requests)) < len(requests)
    seen = set()
    last = -1
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        minute, stop, line, fare, fee, credit = row
        assert last <= minute and 0 <= minute < 1440 and 100 <= stop <= 999
        assert line > 0 and min(fare, fee, credit) >= 0
        assert 0 <= fare+fee-credit < 10000
        last = minute
        key = workload.project(row)
        assert type(key) is int and divmod(key, 10000) == (stop, fare+fee-credit)
        seen.add(key)
    assert len(seen) < len(rows)

    expected = reference(rows, requests)
    assert -1 in expected and max(expected) >= 0
    for questions, wanted in ((requests, expected), (requests[::-1], expected[::-1])):
        actual = workload.special(rows, questions)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == wanted
    return expected


def boundaries():
    # Same timestamp, two decompositions of one price, same price at another
    # stop, a free fare, a final-row hit, and unlisted and negative keys.
    rows = ((0, 201, 10, 250, 30, 20), (0, 201, 11, 200, 60, 0),
            (0, 202, 12, 260, 0, 0), (0, 201, 13, 40, 0, 40))
    rows += tuple((i, 350, 25, 230, 25, 0) for i in range(1, 252))
    rows += ((252, 999, 88, 9999, 0, 0),)
    keys = (2010260, 2020260, 2010000, 9999999, 2010260, 3500255,
            3500256, -1, 2010001, 9999998, 2020260, 9999999)
    assert verify(rows, keys) == (0, 2, 3, 255, 0, 4, -1, -1, -1, -1, 2, 255)


def main():
    if not __debug__:
        raise SystemExit("Enable assertions for these checks")
    boundaries()
    saved = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert all(type(v) is tuple and len(v) == 2 for v in jobs.values())
        day, normal = jobs["ordinary"]
        night, event = jobs["adverse"]
        assert len(day) == 1024 and len(night) == 1384
        assert night[:len(day)] == day
        assert day[-1][0] < 22*60 <= night[len(day)][0]
        assert len(normal) == 40 and len(event) == 68
        for kind, (rows, requests) in jobs.items():
            answers = verify(rows, requests)
            assert answers.count(-1) == (4 if kind == "ordinary" else 12)
            assert sum(i >= len(day) for i in answers) == (0 if kind == "ordinary" else 52)
            if kind in saved:
                old_rows, old_questions, old_answers = saved[kind]
                assert old_rows != rows and old_questions != requests and old_answers != answers
                assert workload.special(old_rows, old_questions) == old_answers
            saved[kind] = rows, requests, answers
            print(seed, kind, len(rows), "rows", len(requests), "queries", answers.count(-1), "missing")
        assert jobs == workload.cases(seed)
    print("All projections, first positions, types and order checks passed.")


if __name__ == "__main__":
    main()
