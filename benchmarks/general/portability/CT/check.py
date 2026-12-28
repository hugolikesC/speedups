"""Check menu arithmetic and first-match semantics without an optimizer."""

from workload import cases, project, special


def reference(rows, wanted):
    if not 0 <= wanted < 720:
        return -1
    panel, run = divmod(wanted, 6)
    rest, back = divmod(panel, 2)
    rest, finish = divmod(rest, 3)
    size, paper = divmod(rest, 4)
    for i, row in enumerate(rows):
        if row[:5] == (size, paper, finish, back, run):
            return i
    return -1


def compare(rows, requests):
    expected = tuple(reference(rows, k) for k in requests)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    return answer, expected


def check_case(sample, missing):
    assert type(sample) is tuple
    rows, requests = sample
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(k) is int and 0 <= k < 720 for k in requests)
    assert len(set(requests)) > 1
    first = {}
    for i, row in enumerate(rows):
        assert type(row) is tuple and len(row) == 7
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        s, p, f, b, r, price, days = row
        assert 0 <= s < 5 and 0 <= p < 4 and 0 <= f < 3 and b in (0, 1)
        assert 0 <= r < 6 and (f != 2 or r >= 3) and price > 0 and days > 0
        k = project(row)
        assert type(k) is int and 0 <= k < 720
        if k in first:
            earlier = rows[first[k]]
            assert earlier[:5] == row[:5] and earlier[5] < price
        else:
            first[k] = i
        assert reference(rows, k) == first[k]
    assert len(rows) == 630 and len(first) == 600
    for start in range(0, len(requests), 6):
        key = requests[start]
        assert key % 6 == 0 and requests[start:start + 6] == tuple(range(key, key + 6))
    answer, expected = compare(rows, requests)
    assert answer.count(-1) == missing and any(0 <= i < 30 for i in answer)
    for lo in range(0, 720, 60):
        compare(rows, tuple(range(lo, lo + 60)))
    return answer, expected


def edges():
    # Price order must never replace row priority. Exercise both menu ends.
    last = (4, 3, 2, 1, 5, 12000, 4)
    first = (0, 0, 0, 0, 0, 950, 2)
    cheap = (4, 3, 2, 1, 5, 8000, 2)
    rows = (last,) + (first,) * 254 + (cheap,)
    requests = (719, 0, 1, -1, 720, 719, 0, -(2**30), 2**30 - 1, 0, 718, 719)
    original, expected = compare(rows, requests)
    compare(rows[::-1], requests[::-1])
    assert original == expected and original[:3] == (0, 1, -1)
    assert type(project(first)) is int and project(first) == 0
    assert type(project(last)) is int and project(last) == project(cheap) == 719


def main():
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        for name, missing in (("ordinary", 3), ("adverse", 36)):
            saved.append(check_case(data[name], missing))
        assert data == cases(seed)
    edges()
    for name in ("ordinary", "adverse"):
        a, b = cases(1)[name], cases(2)[name]
        assert a[0] != b[0] and a[1] != b[1]
    assert all(answer == expected for answer, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
