"""Run from this directory with python3 -B check.py."""

from workload import cases, project, special


def reference(rows, requests):
    cells = [r[3:5] if r[2] == 0 else r[5:7] for r in rows]
    results = []
    for wanted in requests:
        point = divmod(wanted, 100)
        results.append(next((i for i, cell in enumerate(cells) if point == cell), -1))
    return tuple(results)


def integer(x):
    return type(x) is int and -(1 << 30) <= x < 1 << 30


def verify(sample):
    rows, requests = sample
    assert type(sample) is type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(integer(x) for x in requests) and len(set(requests)) > 1
    assert rows == tuple(sorted(rows, key=lambda r: (-r[0], r[1], r[2])))
    keys = set()
    for r in rows:
        assert type(r) is tuple and len(r) == 7 and all(map(integer, r))
        assert r[2] in (0, 1)
        key = project(r)
        cell = r[3:5] if r[2] == 0 else r[5:7]
        assert 0 <= cell[0] < 7 and 1 <= cell[1] <= 48
        assert type(key) is int and divmod(key, 100) == cell
        keys.add(key)
    assert len(keys) < len(rows)
    expected = reference(rows, requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected and -1 in actual and max(actual) >= 0
    return actual, expected


def edges():
    # One move from Monday room 1 to Sunday room 48, plus a competing
    # cancellation. Escalating that cancellation changes the first match.
    move = ((5, 1, 0, 0, 1, 6, 48), (5, 1, 1, 0, 1, 6, 48))
    cancel = (4, 2, 0, 0, 1, -1, -1)
    promoted = (6,) + cancel[1:]
    tail = tuple((1, t, 1, -1, -1, 2, 3) for t in range(3, 255))
    last = ((0, 255, 1, -1, -1, 3, 9),)
    asks = (1, 648, 203, 309, 1, 648, -52, 0, 49, 600, 699, 700)
    a, _ = verify((move + (cancel,) + tail + last, asks))
    b, _ = verify(((promoted,) + move + tail + last, asks))
    assert a == (0, 1, 3, 255, 0, 1) + (-1,) * 6
    assert b == (0, 2, 3, 255, 0, 2) + (-1,) * 6


def main():
    saved = []
    previous = {}
    for seed in (1, 2):
        suite = cases(seed)
        assert type(suite) is dict and tuple(suite) == ("ordinary", "adverse")
        assert suite == cases(seed)
        for name, sample in suite.items():
            rows, asks = sample
            if name in previous:
                assert previous[name][0] != rows and previous[name][1] != asks
            answer, expected = verify(sample)
            saved.append((answer, expected))
            print(seed, name, len(rows), "rows", len(asks), "requests",
                  answer.count(-1), "misses")
        previous = suite
    edges()
    assert all(a == b for a, b in saved)
    print("All checks passed")


if __name__ == "__main__":
    main()
