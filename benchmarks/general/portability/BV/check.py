"""Check first indices, complete sheet contents and status totals."""

from workload import cases, export_pages, project, special


def _verify(rows, requests):
    expected = []
    for page in requests:
        for i, row in enumerate(rows):
            if (page - 1) * 792 <= row[0] < page * 792:
                expected.append(i)
                break
        else:
            expected.append(-1)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == tuple(expected)
    return answer


def _generated(sample):
    rows, requests = sample
    assert type(sample) is type(rows) is type(requests) is tuple
    assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000 and len(set(requests)) > 1
    assert all(type(page) is int for page in requests)
    sheets = []
    order = 0
    for row in rows:
        assert type(row) is tuple and len(row) == 6
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        top, height, role, number, finished, target = row
        if role == 0:
            sheets.append([])
        sheets[-1].append(row)
        assert type(project(row)) is int and project(row) == len(sheets)
        if role == 1:
            order += 1
            assert number == order and 0 <= finished <= target
    for i, sheet in enumerate(sheets):
        assert len(sheet) >= 3 and sheet[0][2] == 0 and sheet[-1][2] == 2
        assert all(row[2] == 1 for row in sheet[1:-1])
        cursor = i * 792
        for top, height, *_ in sheet:
            assert cursor <= top and height > 0
            cursor = top + height
        assert cursor <= (i + 1) * 792
        assert sheet[-1][4:] == tuple(sum(row[k] for row in sheet[1:-1]) for k in (4, 5))

    starts = _verify(rows, requests)
    assert -1 in starts and any(i >= 0 for i in starts)
    expected = tuple(tuple(sheets[p - 1]) if 1 <= p <= len(sheets) else ()
                     for p in requests)
    pages = export_pages(rows, requests)
    assert type(pages) is tuple and all(type(p) is tuple for p in pages)
    assert pages == expected
    return starts


def _edges():
    # The first heading lies exactly on a boundary. Sheet three is blank.
    page = ((0, 24, 0, 0, 0, 0), (40, 20, 1, 1, 2, 3), (768, 24, 2, 0, 2, 3))
    second = tuple((792 + row[0],) + row[1:] for row in page)
    fourth = tuple((2376 + row[0],) + row[1:] for row in page)
    rows = page + second + fourth
    query = (4, 2, 3, 2, 0, -9, 5, 1)
    assert _verify(rows, query) == (6, 3, -1, 3, -1, -1, -1, 0)
    assert export_pages(rows, query) == (fourth, second, (), second, (), (), (), page)
    assert _verify((), (1, -1)) == (-1, -1)
    assert _verify(rows, ()) == ()
    assert tuple(map(project, rows)) == (1, 1, 1, 2, 2, 2, 4, 4, 4)


def main():
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, sample in jobs.items():
            starts = _generated(sample)
            saved.append((sample, starts))
            print(seed, name, len(sample[0]), "bands,", len(starts), "requests,",
                  starts.count(-1), "missing")
    for a, b in zip(saved[:2], saved[2:]):
        assert a[0][0] != b[0][0] and a[0][1] != b[0][1]
    _edges()
    assert all(answer == special(*sample) for sample, answer in saved)
    print("OK: ordered indices, whole pages, totals and edge cases")


if __name__ == "__main__":
    main()
