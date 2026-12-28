"""Check complete exports using an independent allocation per booked unit."""

from itertools import product

from workload import cases, compute, special


def allocate(row):
    depot, sku, total, out, damaged, waiting, due, slots, booked = row
    shelf = total - damaged - out - waiting
    free = shelf
    pending = missed = 0
    for _ in range(booked):
        if free:
            free -= 1
        elif slots and (waiting or due):
            if waiting:
                waiting -= 1
            else:
                due -= 1
            slots -= 1
            pending += 1
        else:
            missed += 1
    return depot, sku, shelf, free, pending, missed


class IndexOnly:
    def __init__(self, data):
        self.data = data

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 9
        return self.data[i]

    def __iter__(self):
        raise AssertionError('compute must only index its input')


def check(rows):
    expected = tuple(allocate(row) for row in rows)
    for result in (special(rows, ()), tuple(map(compute, rows)),
                   tuple(compute(IndexOnly(row)) for row in rows)):
        assert type(result) is tuple and len(result) == len(rows)
        for line, answer in zip(result, expected):
            assert type(line) is tuple and len(line) == 6
            assert all(type(field) is int for field in line)
            assert line == answer, (line, answer)
    return expected


def small():
    for ready, out, repair, queue in product(range(3), repeat=4):
        total = ready + out + repair + queue
        for due, slots, booked in product(range(out + 1), range(4), range(8)):
            yield 17, 405, total, out, repair, queue, due, slots, booked


def main():
    jobs = (cases(1), cases(2))
    for seed, data in enumerate(jobs, 1):
        assert type(data) is dict and tuple(data) == ('ordinary', 'adverse')
        assert data == cases(seed)
        for name, pair in data.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and not requests
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert pair != jobs[2 - seed][name]
            for row in rows:
                assert type(row) is tuple and len(row) == 9
                assert all(type(v) is int and 0 <= v < 2**30 for v in row)
                assert row[3] + row[4] + row[5] <= row[2] and row[6] <= row[3]
            page = check(rows)
            assert tuple(x[:2] for x in page) == tuple(
                (d, sku) for d in range(1, 11) for sku in range(1001, 1037))
            assert any(x[3] for x in page) and any(x[4] for x in page)
            assert any(x[5] for x in page)
            print(seed, name, len(page), 'lines,', sum(x[5] > 0 for x in page), 'with shortages')

    edges = tuple(small())
    for i in range(0, len(edges), 576):
        check(edges[i:i + 576])
    example = (4, 1005, 12, 6, 1, 2, 2, 3, 8)
    assert compute(example) == (4, 1005, 3, 0, 3, 2)
    shuffled = jobs[0]['ordinary'][0][::-1] + (example, example)
    check(shuffled)
    print(len(edges), 'small allocations and reordered export passed')


if __name__ == '__main__':
    main()
