"""Standalone checks for the two label order preview sessions."""

from workload import cases, project, special


def reference_key(row):
    key = row[0]
    for radix, value in zip((1000, 10, 10, 10), row[1:5]):
        key = key * radix + value
    return key


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int and -(2**30) <= q < 2**30 for q in requests)
    assert len(set(requests)) > 1
    keys = []
    for row in rows:
        assert type(row) is tuple and len(row) == 8
        assert all(type(v) is int and -(2**30) <= v < 2**30 for v in row)
        key = reference_key(row)
        actual = project(row)
        assert type(actual) is int and actual == key
        keys.append(key)
    assert len(set(keys)) < len(rows)
    expected = tuple(next((i for i, key in enumerate(keys) if key == q), -1)
                     for q in requests)
    assert -1 in expected
    result = special(rows, requests)
    assert type(result) is tuple and all(type(v) is int for v in result)
    assert result == expected
    assert special(rows, requests[::-1]) == expected[::-1]
    return result


def session(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
    for name, job in jobs.items():
        assert type(job) is tuple
        rows, requests = job
        assert (len(rows), len(requests)) == (744, 33)
        assert len({r[:5] for r in rows}) == 648
        assert tuple(sorted(rows, key=lambda r: (r[6], r[7], r[5]))) == rows
        answers = verify(rows, requests)
        assert answers.count(-1) == (1 if name == "ordinary" else 29)
        if name == "adverse":
            assert all(b - a == 1000000 for a, b in zip(requests, requests[1:]))
    assert jobs["ordinary"][0] == jobs["adverse"][0]
    assert jobs == cases(seed)
    return jobs


def edges():
    # Two presses quote the same options. A later lower price does not
    # displace the earlier dispatch. Swapped dimensions represent a new cut.
    early = (30, 40, 1, 2, 0, 1, 1, 2900)
    late = (30, 40, 1, 2, 0, 2, 2, 2600)
    rotated = (40, 30, 1, 2, 0, 1, 3, 2500)
    rows = (early,) + (late,) * 254 + (rotated,)
    requests = (30040120, 40030120, 30040121, -1, 0, 2**30 - 1) * 2
    saved = verify(rows, requests)
    assert saved == (0, 255, -1, -1, -1, -1) * 2
    assert special((rotated,) * 256, requests) == (-1, 0, -1, -1, -1, -1) * 2
    assert saved == (0, 255, -1, -1, -1, -1) * 2


def main():
    a, b = session(1), session(2)
    for name in a:
        assert a[name][0] != b[name][0] and a[name][1] != b[name][1]
    edges()
    print("Preview sessions, first-match order, missing codes and exact types passed.")


if __name__ == "__main__":
    main()
