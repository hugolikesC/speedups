"""Independent first-match and data-contract checks. Run with python3 -B check.py."""

from workload import cases, project, special


def reference(rows, requests):
    answers = []
    for number in requests:
        desk, serial = divmod(number, 1_000_000)
        for i, (_, d, s, _) in enumerate(rows):
            if d == desk and s == serial:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def verify(rows, requests):
    for row in rows:
        key = project(row)
        assert type(key) is int and divmod(key, 1_000_000) == row[1:3]
    answers = special(rows, requests)
    assert type(answers) is tuple and all(type(i) is int for i in answers)
    assert answers == reference(rows, requests)
    return answers


def check_batch(batch, missing):
    assert type(batch) is tuple and len(batch) == 2
    rows, requests = batch
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and len(requests) == 66
    assert len(rows) * len(requests) <= 120_000
    assert all(type(x) is int and 0 < x < 2**30 for x in requests)
    assert tuple(sorted(rows)) == rows
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(x) is int and 0 <= x < 2**30 for x in row)
        minute, desk, serial, contact = row
        assert minute <= 960 and 10 <= desk <= 69 and 0 < serial < 1_000_000
        assert contact in (1, 2)
    assert len({project(row) for row in rows}) == len(rows) - 12
    assert [number // 1_000_000 for number in requests[:60]] == list(range(10, 70))
    assert len(set(requests[60:])) == 6
    assert set(requests[60:]).issubset(requests[:60])
    got = verify(rows, requests)
    assert got.count(-1) == missing
    for number, index in zip(requests[60:], got[60:]):
        assert index >= 0 and rows[index][3] == 1
        assert sum(project(row) == number for row in rows) == 2
    assert verify(rows, requests[::-1]) == got[::-1]


def check_edges():
    # Three desks issue the same serials. The first ticket also has a reply.
    rows = tuple((i, 10 + i % 3, 100 + i // 3, 1) for i in range(254))
    rows += ((254, 10, 100, 2), (255, 69, 999999, 1))
    cards = (10_000_100, 11_000_100, 12_000_100, 10_000_101,
             10_000_100, 13_000_100, 69_999_999, 10_999_999,
             69_000_001, 11_000_101, 69_999_999, 13_000_100)
    saved = verify(rows, cards)
    assert saved == (0, 1, 2, 3, 0, -1, 255, -1, -1, 4, 255, -1)
    # Acknowledging the first contact moves that ticket's first pending row.
    updated = rows[1:] + ((256, 11, 100, 2),)
    assert verify(updated, cards) == (253, 0, 1, 2, 253, -1, 254, -1, -1, 3, 254, -1)
    assert verify(rows, cards) == saved


def main():
    if not __debug__:
        raise SystemExit("Enable assertions to run the checks.")
    first = cases(1)
    second = cases(2)
    for batches in (first, second):
        assert type(batches) is dict and tuple(batches) == ("ordinary", "adverse")
        check_batch(batches["ordinary"], 6)
        check_batch(batches["adverse"], 48)
        assert batches["ordinary"][0] == batches["adverse"][0]
    for name in first:
        assert first[name][0] != second[name][0]
        assert first[name][1] != second[name][1]
    check_edges()
    assert first == cases(1) and second == cases(2)
    print("OK")


if __name__ == "__main__":
    main()
