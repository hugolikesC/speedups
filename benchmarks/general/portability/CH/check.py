"""Run with python3 -B check.py from this directory."""

from workload import cases, project, special


def _tag(row):
    _, depot, setting, scan, _ = row
    if setting == 0:
        return scan
    return int(f"{depot:02d}{scan:05d}")


def _verify(rows, requests):
    tags = tuple(_tag(row) for row in rows)
    for row, tag in zip(rows, tags):
        actual = project(row)
        assert type(actual) is int and actual == tag
    expected = tuple(next((i for i, tag in enumerate(tags) if tag == wanted), -1)
                     for wanted in requests)
    got = special(rows, requests)
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected
    return got, expected


def main():
    # The earlier scan in event time can arrive later in the upload sequence.
    tiny = ((36, 12, 0, 1200007, 1), (31, 12, 1, 7, 0),
            (40, 11, 1, 7, 0), (48, 99, 1, 99999, 1))
    saved = [_verify(tiny, (1200007, 1100007, -1, 1200007, 9999999))]
    assert saved[0][0] == (0, 2, -1, 0, 3)
    saved.extend((_verify((), (1100007,)), _verify(tiny, ())))
    previous = None
    for seed in (1, 2):
        pair = cases(seed)
        assert type(pair) is dict and tuple(pair) == ("ordinary", "adverse")
        assert cases(seed) == pair
        if previous is not None:
            assert all(pair[name] != previous[name] for name in pair)
        previous = pair
        misses = []
        for name, sample in pair.items():
            assert type(sample) is tuple and len(sample) == 2
            rows, requests = sample
            assert type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert len(set(requests)) > 1
            assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in requests)
            assert {row[2] for row in rows} == {0, 1}
            order = []
            for row in rows:
                assert type(row) is tuple and len(row) == 5
                assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
                minute, depot, local, value, stage = row
                assert 0 <= minute < 600 and 11 <= depot <= 18 and stage in (0, 1)
                if local:
                    assert 1 <= value <= 99999
                else:
                    assert 11 <= value // 100000 <= 18 and value % 100000
                period = 30 if local else 5
                order.append((minute + (-minute) % period, minute))
            assert order == sorted(order)
            distinct = len({_tag(row) for row in rows})
            assert distinct < len(rows)
            result, want = _verify(rows, requests)
            saved.append((result, want))
            misses.append(result.count(-1))
            assert 0 < misses[-1] < len(requests)
            print(seed, name, len(rows), distinct, len(requests), misses[-1])
        assert pair["ordinary"][1] == pair["adverse"][1]
        assert misses[1] > misses[0]
    assert all(a == b for a, b in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main()
