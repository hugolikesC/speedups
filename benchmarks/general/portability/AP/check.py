"""Check receipt matching against the printed codes and a linear scan."""

import workload


def printed(row):
    _, depot, serial, state = row
    if state in (0, 2):
        return 0
    return int(f'{depot}{serial:05d}')


def compare(rows, requests):
    keys = tuple(printed(row) for row in rows)
    for row, key in zip(rows, keys):
        actual = workload.project(row)
        assert type(actual) is int and actual == key
    expected = tuple(next((i for i, key in enumerate(keys) if key == wanted), -1)
                     for wanted in requests)
    answer = workload.special(rows, requests)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    return answer


def edges():
    # A returned unit of the same kit comes first. Another depot reused
    # the serial. Leading zeros, duplicates and non-receipt queries matter.
    records = ((201, 10, 7, 2), (202, 11, 7, 1), (203, 10, 7, 1),
               (204, 10, 7, 1), (205, 10, 9, 0), (206, 99, 99999, 1))
    rows = records + tuple((i, 11, i, 0) for i in range(500, 750))
    wanted = (1000007, 1100007, 1000009, 0, -7, 9999999) * 2
    assert compare(rows, wanted) == (2, 1, -1, 0, -1, 5) * 2
    out = tuple((i, 12, i, 1) for i in range(1, 257))
    idle = tuple((i, 12, i, 0) for i in range(1, 257))
    queries = (0, 1200256, 1200001, -1) * 3
    assert compare(out, queries) == (-1, 255, 0, -1) * 3
    assert compare(idle, queries) == (0, -1, -1, -1) * 3


def main():
    edges()
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert tuple(cases) == ('ordinary', 'adverse')
        assert cases == workload.cases(seed)
        assert cases['ordinary'][0] == cases['adverse'][0]
        for name, pair in cases.items():
            rows, requests = pair
            if previous is not None:
                assert rows != previous[name][0] and requests != previous[name][1]
            assert type(pair) is type(rows) is type(requests) is tuple
            assert 256 <= len(rows) <= 2048 and 12 <= len(requests) <= 96
            assert len(rows) * len(requests) <= 120000
            assert all(type(r) is tuple and len(r) == 4 for r in rows)
            assert all(type(x) is int and -(1 << 30) <= x < (1 << 30)
                       for values in (*rows, requests) for x in values)
            active = [printed(r) for r in rows if r[3] == 1]
            assert len(set(active)) == 30 < len(active) < len(rows) // 10
            assert len(set(requests)) > 1
            answer = compare(rows, requests)
            assert answer.count(-1) == (6 if name == 'ordinary' else 54)
            print(seed, name, len(active), 'out of', len(rows), 'on hire,',
                  answer.count(-1), 'missing of', len(requests))
        previous = cases
    print('All receipt checks passed.')


if __name__ == '__main__':
    main()
