"""Standalone checks for regional station profile lookup."""

from workload import cases, project, special


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int and -(1 << 30) <= q < (1 << 30) for q in requests)
    assert len(set(requests)) > 1
    codes = []
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        assert 1 <= row[1] <= 99 and 1 <= row[2] <= 999
        code = int(f"{row[1]}{row[2]:03d}")
        key = project(row)
        assert type(key) is int and key == code
        codes.append(code)
    assert len(set(codes)) < len(rows)
    expected = tuple(next((i for i, code in enumerate(codes) if code == q), -1)
                     for q in requests)
    assert -1 in expected
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer


def boundaries():
    # Equal effective dates keep the registry's own ordering.
    rows = ((42, 99, 999, -5, 200, 2), (42, 1, 1, 7, 100, -4),
            (42, 99, 999, -5, 200, 5), (40, 1, 1, 7, 100, 6))
    rows += ((39, 1, 999, 18, 250, 0),) * 251
    rows += ((12, 99, 1, 10, 500, 3),)
    requests = (99999, 1001, 1999, 99001, -1, 1000, 0, 99999,
                1001, 99001, -(1 << 30), (1 << 30) - 1)
    saved = verify(rows, requests)
    assert saved == (0, 1, 4, 255, -1, -1, -1, 0, 1, 255, -1, -1)
    assert verify(rows, tuple(range(12))) == (-1,) * 12
    return saved


def main():
    saved = boundaries()
    first = cases(1)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"][0] == jobs["adverse"][0]
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            if seed == 2:
                assert rows != first[name][0] and requests != first[name][1]
            assert all(a[0] >= b[0] for a, b in zip(rows, rows[1:]))
            answer = verify(rows, requests)
            assert len(requests) == 64 and answer.count(-1) == 8
            assert len(set(requests)) == (8 if name == "ordinary" else 64)
            assert verify(rows, requests[::-1]) == answer[::-1]
            print(seed, name, len(rows), "rows,", len(requests), "requests,",
                  len(set(requests)), "station codes,", answer.count(-1), "missing")
    assert saved == (0, 1, 4, 255, -1, -1, -1, 0, 1, 255, -1, -1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
