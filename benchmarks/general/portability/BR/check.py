"""Validate page coverage and compare every answer with a row-by-row search."""

from workload import cases, project, special


def reference(rows, requests):
    result = []
    for wanted in requests:
        queue, stage = divmod(wanted, 3)
        for index, row in enumerate(rows):
            if row[1] == queue and row[2] == stage:
                result.append(index)
                break
        else:
            result.append(-1)
    return tuple(result)


def compare(rows, requests):
    expected = reference(rows, requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    return actual, expected


def validate(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert len(requests) % 3 == 0
    queues = len(requests) // 3
    assert 16 <= queues <= 24
    assert all(type(w) is int for w in requests)
    assert requests == tuple(range(3, 3 + len(requests)))
    assert rows == tuple(sorted(rows, key=lambda row: (-row[3], row[0])))
    assert len({row[0] for row in rows}) == len(rows)
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        ticket, queue, stage, minutes = row
        assert ticket > 0 and 1 <= queue < queues and stage in (0, 1, 2)
        assert 0 <= minutes < (360, 2880, 10080)[stage]
        key = project(row)
        assert type(key) is int and divmod(key, 3) == (queue, stage)
        keys.add(key)
    assert len(keys) < len(rows) and keys < set(requests)


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch["ordinary"][1] == batch["adverse"][1]
        for name, job in batch.items():
            assert type(job) is tuple and len(job) == 2
            if previous is not None:
                assert job != previous[name]
            rows, requests = job
            validate(rows, requests)
            stages = {row[2] for row in rows}
            assert stages == ({0} if name == "adverse" else {0, 1, 2})
            pair = compare(rows, requests)
            saved.append(pair)
            compare(rows, requests[::-1] + requests[:3])
            print(seed, name, "rows", len(rows), "cells", len(requests),
                  "empty", pair[0].count(-1))
        assert batch == cases(seed)
        previous = batch

    # Equal waits use ticket order. Identical stage numbers in other queues
    # and other stages in the same queue must stay distinct.
    rows = ((4, 1, 0, 90), (7, 1, 0, 90), (2, 2, 0, 45),
            (5, 1, 2, 20), (1, 1, 0, 0))
    requests = (6, 3, 5, 4, 3, -1, 0, 900)
    assert compare(rows, requests)[0] == (2, 0, 3, -1, 0, -1, -1, -1)
    compare((), requests)
    compare(rows, ())
    compare(((1, 1, 2, 0),), (3, 5, 5))
    assert all(answer == expected for answer, expected in saved)
    print("Support queue checks passed")


if __name__ == "__main__":
    main()
