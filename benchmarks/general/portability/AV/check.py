"""Independent checks for desk and language queue lookups."""

from workload import cases, project, special


def locate(rows, wanted):
    desk, language = divmod(wanted, 10)
    for index, (_, _, area, guessed, confirmed) in enumerate(rows):
        if area == desk:
            assigned = guessed if confirmed == 0 else confirmed
            if assigned == language:
                return index
    return -1


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int for q in requests) and len(set(requests)) > 1
    previous = -1
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 5
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        minute, channel, desk, guessed, confirmed = row
        assert previous <= minute and 1 <= channel <= 3 and 1 <= desk <= 8
        assert 1 <= guessed <= 6 and 0 <= confirmed <= 6
        previous = minute
        key = project(row)
        assert type(key) is int
        assert divmod(key, 10) == (desk, confirmed if confirmed != 0 else guessed)
        keys.add(key)
    assert len(keys) < len(rows)
    expected = tuple(locate(rows, q) for q in requests)
    assert -1 in expected
    answers = special(rows, requests)
    assert type(answers) is tuple and all(type(x) is int for x in answers)
    assert answers == expected
    return answers


def edges():
    # Equal-minute arrivals keep intake order. A corrected ticket leaves its
    # original queue and can take priority over a later ticket in another.
    rows = ((3, 2, 1, 1, 6), (3, 1, 1, 6, 0), (3, 1, 1, 1, 0))
    rows += ((4, 3, 4, 2, 0),) * 252 + ((5, 2, 8, 1, 6),)
    queries = (16, 11, 86, 81, 42, 0, -14, 100, 87, 16, 12, 42) * 8
    assert verify(rows, queries)[:5] == (0, 2, 255, -1, 3)
    rows = ((0, 1, 3, 4, 0),) * 2047 + ((1, 1, 3, 4, 1),)
    queries = (31, 34, 32, -1, 86, 30, 99, -(1 << 30), (1 << 30) - 1) * 6
    assert verify(rows, queries)[:3] == (2047, 0, -1)


def main():
    edges()
    first = cases(1)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, (rows, requests) in jobs.items():
            if seed == 2:
                assert rows != first[name][0] and requests != first[name][1]
            answers = verify(rows, requests)
            assert any(i >= 0 for i in answers)
            saved.append((rows, requests, answers))
            print(seed, name, len(rows), len(requests), answers.count(-1),
                  sum(row[4] != 0 for row in rows))
    for rows, requests, answer in reversed(saved):
        assert answer == special(rows, requests)
    print("checks passed")


if __name__ == "__main__":
    main()
