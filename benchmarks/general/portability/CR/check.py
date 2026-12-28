"""Check first-index lookups by laying out both sides of each margin edit."""

from workload import cases, project, special


def fits(entry, column):
    depth, label, heading, page = entry
    x = 12 * depth
    if label:
        x += label + 5
    x += heading
    page_left = column - 6 * len(str(page))
    return page_left - x >= 18


def reference(rows, width):
    for i, entry in enumerate(rows):
        if fits(entry, width - 1) != fits(entry, width):
            return i
    return -1


def check(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120_000
    assert all(type(w) is int and -2**30 <= w < 2**30 for w in requests)
    assert len(set(requests)) > 1
    keys = set()
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        assert all(type(v) is int and -2**30 <= v < 2**30 for v in row)
        depth, label, title, page = row
        assert 0 <= depth <= 2 and 0 <= label <= 36
        assert title > 0 and 1 <= page <= 9999
        k = project(row)
        assert type(k) is int and fits(row, k) and not fits(row, k - 1)
        keys.add(k)
    assert len(keys) < len(rows)
    expected = tuple(reference(rows, w) for w in requests)
    actual = special(rows, requests)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected and -1 in actual
    assert special(rows, requests[::-1]) == expected[::-1]
    return actual, expected


def main():
    saved = []
    previous = {}
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert cases(seed) == samples
        for name, sample in samples.items():
            assert type(sample) is tuple and len(sample) == 2
            rows, requests = sample
            if name in previous:
                assert rows != previous[name][0] and requests != previous[name][1]
            previous[name] = sample
            assert all(abs(a - b) <= 1 for a, b in zip(requests, requests[1:]))
            answer, expected = check(rows, requests)
            saved.append((answer, expected))
            assert any(i >= 0 for i in answer)
            if name == "ordinary":
                assert len(set(requests)) < len(requests)
            else:
                assert len(set(requests)) == len(requests)
                assert all(i == -1 or i >= len(rows) - 41 for i in answer)

    pages = (1, 9, 10, 99, 100, 999, 1000, 9999)
    rows = tuple((0, 0, 100, p) for p in pages for _ in range(32))
    wanted = (142, 124, 130, 136, 124, 123, 125, 131, 137, 143, 0, -1)
    assert check(rows, wanted)[0][:5] == (192, 0, 64, 128, 0)
    rows = ((1, 6, 100, 9),) * 255 + ((2, 36, 266, 9999),)
    wanted = (373, 147, 372, 374, 147, 373, 146, 148, 0, -1, -2**30, 2**30 - 1)
    assert check(rows, wanted)[0][:2] == (255, 0)
    check(((0, 0, 100, 1),) * 256, tuple(range(40, 52)))
    assert all(answer == expected for answer, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
