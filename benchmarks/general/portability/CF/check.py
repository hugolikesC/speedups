"""Type-sensitive parcel import checks against a manifest-based search."""

from workload import cases, project, special


def reference(rows, label):
    shipment, ordinal = divmod(label, 100)
    for i, (_, base, number, piece, _, _, _) in enumerate(rows):
        display = piece if base == 1 else piece + 1
        if number == shipment and display == ordinal:
            return i
    return -1


def audit(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(w) is int for w in requests) and len(set(requests)) > 1
    keys = set()
    for r in rows:
        assert type(r) is tuple and len(r) == 7
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in r)
        device, base, shipment, piece, total, status, minute = r
        assert device >= 0 and base in (0, 1) and 1000000 <= shipment <= 9999999
        assert 1 <= total <= 99 and base <= piece < base + total
        assert status in (0, 1, 2) and 0 <= minute < 1440
        ordinal = piece if base else piece + 1
        key = project(r)
        assert type(key) is int and key == int(f"{shipment}{ordinal:02d}")
        keys.add(key)
    assert len(keys) < len(rows)
    expected = tuple(reference(rows, w) for w in requests)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert -1 in expected and got == expected
    return got, expected


def edges():
    head = ((12, 1, 9999999, 99, 99, 1, 1439),
            (33, 0, 9999999, 98, 99, 0, 0),
            (12, 1, 1000000, 1, 3, 1, 1000),
            (33, 0, 1000000, 1, 3, 0, 500),
            (33, 0, 1000000, 0, 3, 0, 500))
    rows = head + tuple((45, 0, 2000000 + i, 0, 1, 0, 450) for i in range(251))
    queries = (999999999, 100000001, 100000002, 100000003,
               999999999, 100000000, 0, -1, 200025001,
               200000001, 100000001, 999999998)
    answer, _ = audit(rows, queries)
    assert answer == (0, 2, 3, -1, 0, -1, -1, -1, 255, 5, 2, -1)
    audit(rows[::-1], queries[::-1])
    audit(rows, tuple(range(-96, 0)))


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for payload in jobs.values():
            assert type(payload) is tuple and len(payload) == 2
            rows, requests = payload
            assert {row[1] for row in rows} == {0, 1}
            result = audit(rows, requests)
            assert any(i >= 0 for i in result[0])
            saved.append(result)
        assert jobs == cases(seed)
    for name in ("ordinary", "adverse"):
        assert cases(1)[name] != cases(2)[name]
    edges()
    assert all(answer == expected for answer, expected in saved)
    print("ok")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    main()
