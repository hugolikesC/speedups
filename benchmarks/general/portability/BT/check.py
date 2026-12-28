"""Run independently with python3 -B check.py."""

from workload import cases, project, special


def reference(rows, requests):
    answers = []
    for wanted in requests:
        for i, (_, number, _, _, _) in enumerate(rows):
            if number == wanted:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert 1 < len(set(requests)) and all(type(k) is int for k in requests)
    assert len(rows) * len(requests) <= 120000
    ends = [0] * 5
    previous = {}
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        start, order, station, units, minutes = row
        assert type(project(row)) is int and project(row) == order
        assert units > 0 and minutes > 0 and 1 <= station <= 5
        assert start >= ends[station - 1]
        ends[station - 1] = start + minutes
        if order in previous:
            last, quantity, end = previous[order]
            assert station == last + 1 and quantity == units and start >= end + 5
        previous[order] = station, units, start + minutes
    assert len(previous) < len(rows) and tuple(sorted(rows)) == rows
    expected = reference(rows, requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected and -1 in actual and max(actual) >= 0
    return actual, expected


def edge():
    # Two orders can start at the same minute on different stations.
    # One order first appears at the final row. Repeated requests are legal.
    rows = [(0, 20, 4, 10, 5), (0, 30, 5, 11, 5), (10, 20, 5, 10, 5)]
    rows.extend((20 + 6 * i, 100 + i, 5, 10, 5) for i in range(253))
    requests = (20, 30, 352, -1, 20, 351, 100, 20, 353, 30, 352, 0)
    got, _ = verify(tuple(rows), requests)
    assert got == (0, 1, 255, -1, 0, 254, 3, 0, -1, 1, 255, -1)


def main():
    saved = []
    prior = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert len(requests) == (48 if name == "ordinary" else 16)
            if prior:
                assert rows != prior[name][0] and requests != prior[name][1]
            actual, expected = verify(rows, requests)
            saved.append((actual, expected))
            print(seed, name, len(rows), len(requests), actual.count(-1))
        assert jobs == cases(seed)
        prior = jobs
    edge()
    assert all(answer == expected for answer, expected in saved)
    print("Order status checks passed")


if __name__ == "__main__":
    main()
