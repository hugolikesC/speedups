"""Independent first-match checks for a depot scan ledger."""

import workload


def reference(rows, requests):
    result = []
    for wanted in requests:
        for i, (_, parcel, _, _) in enumerate(rows):
            if parcel == wanted:
                result.append(i)
                break
        else:
            result.append(-1)
    return tuple(result)


def check(rows, requests):
    assert type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000
    assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in requests)
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        key = workload.project(row)
        assert type(key) is int and key == row[1]
    expected = reference(rows, requests)
    got = workload.special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    return got, expected


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        samples = workload.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert samples == workload.cases(seed)
        for name, job in samples.items():
            assert type(job) is tuple and len(job) == 2
            rows, requests = job
            if previous is not None:
                assert rows != previous[name][0] and requests != previous[name][1]
            assert tuple(sorted(rows)) == rows
            assert len({row[1] for row in rows}) * 2 == len(rows)
            saved.append(check(rows, requests))
            got = saved[-1][0]
            assert -1 in got and any(i >= 0 for i in got)
            assert all(i == -1 or rows[i][2] == 0 for i in got)
            assert len(set(requests)) > 1
            if name == "ordinary":
                assert 6 <= len(set(requests)) <= 9
            else:
                assert len(set(requests)) == 64 and got.count(-1) == 16
            print(seed, name, len(rows), len(requests), len(set(requests)), got.count(-1))
        previous = samples

    # Tied timestamps, repeated inquiries, all found, all missing, mixed order.
    for n in (256, 2048):
        labels = tuple(200_000_000 + i for i in range(n // 2))
        rows = tuple((t, parcel, t, 3) for t in (0, 1) for parcel in labels)
        absent = 900_000_000
        for requests in ((labels[-1], labels[0], labels[1]) * 4,
                         tuple(absent + j for j in range(12)),
                         (absent, labels[-1], labels[0], labels[-1]) * 6):
            saved.append(check(rows, requests))

    # A partial ledger can contain a final intake with no handling scan yet.
    rows = tuple((j, 300_000_000 + j // 2, j % 2, 7) for j in range(257))
    saved.append(check(rows, (300_000_128, 300_000_000, 899_999_999) * 32))
    assert saved[-1][0] == (256, 0, -1) * 32
    assert all(got == expected for got, expected in saved)
    print("ok")


if __name__ == "__main__":
    main()
