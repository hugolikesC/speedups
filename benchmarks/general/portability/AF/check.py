"""Independent row-wise checks for store pricing."""

from workload import cases, project, special


def reference(rows, requests):
    result = []
    for key in requests:
        product, level = divmod(key, 10)
        for i, row in enumerate(rows):
            if row[0] == product and row[1] == level:
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(k) is int and -(1 << 30) <= k < (1 << 30) for k in requests)
    assert len(set(requests)) > 1
    seen = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        key = project(row)
        assert type(key) is int and divmod(key, 10) == row[:2]
        seen.add(key)
    assert len(seen) < len(rows)
    expected = reference(rows, requests)
    assert -1 in expected
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected
    return answer


def edges():
    # A cheaper later offer cannot displace the first eligible offer.
    rows = ((17, 0, 0, 500), (17, 0, 1, 450), (17, 1, 1, 725))
    rows += ((17, 0, 2, 600), (17, 1, 2, 800))
    rows += tuple((k, 1, 2, 800) for k in range(100, 350))
    rows += ((99999999, 4, 2, 9999),)
    keys = (170, 171, 172, 179, 999999994, 3491, 1001, 170, 0, -1, 171, 999999994)
    saved = check(rows, keys)
    assert saved == (0, 2, -1, -1, 255, 254, 5, 0, -1, -1, 2, 255)
    changed = ((18, 0, 0, 500),) + rows[1:]
    assert check(changed, keys)[0] == 1
    assert saved[0] == 0


def main():
    edges()
    previous = None
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, pair in batch.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, keys = pair
            answer = check(rows, keys)
            assert len(keys) == 60
            assert [r[2] for r in rows] == sorted(r[2] for r in rows)
            if name == "ordinary":
                assert tuple(k % 10 for k in keys) == tuple(range(5)) * 12
                groups = [{r[:2] for r in rows if r[2] == g} for g in range(3)]
                assert len(groups[0] & groups[1] & groups[2]) >= 8
                assert sum(tier == 4 for _, tier in groups[2]) == 8
            else:
                assert all(k % 10 == 4 for k in keys)
                assert answer.count(-1) >= 52
                assert all(i < 0 or rows[i][2] == 2 for i in answer)
            if previous is not None:
                assert rows != previous[name][0] and keys != previous[name][1]
        assert batch["ordinary"][0] == batch["adverse"][0]
        previous = batch
    print("OK")


if __name__ == "__main__":
    main()
