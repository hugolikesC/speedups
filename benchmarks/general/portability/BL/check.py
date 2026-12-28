"""Independent field-based first-match checks for the rental board."""

from workload import cases, project, special


def _decode(key):
    wave, slot = divmod(key, 72)
    branch, variant = divmod(slot, 18)
    model, size = divmod(variant, 3)
    return wave, branch, model, size


def _fields(row):
    wave, unit, model, size, depot, mode, dest, minutes, km = row
    return wave, depot if mode == 0 else dest, model, size


def _reference(rows, requests):
    answers = []
    for query in requests:
        fields = _decode(query)
        for i, row in enumerate(rows):
            if _fields(row) == fields:
                answers.append(i)
                break
        else:
            answers.append(-1)
    return tuple(answers)


def _verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(q) is int for q in requests) and len(set(requests)) > 1
    keys = []
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        wave, unit, model, size, depot, mode, dest, minutes, km = row
        assert 0 <= wave < 3 and 0 <= model < 6 and 0 <= size < 3
        assert 0 <= depot < 4 and min(unit, minutes, km) >= 0
        assert (mode == 0 and dest == -1) or (mode == 1 and 0 <= dest < 4 and dest != depot)
        key = project(row)
        assert type(key) is int and _decode(key) == _fields(row)
        keys.append(key)
    assert len(set(keys)) < len(keys)
    expected = _reference(rows, requests)
    answer = special(rows, requests)
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected and -1 in answer
    return answer, expected


def _edges():
    # The earlier transfer to depot zero wins over a local offer. Its source
    # depot has no matching offer. The two later waves use the same model.
    rows = ((0, 1000, 1, 2, 3, 1, 0, 34, 90), (0, 1001, 1, 2, 0, 0, -1, 1, 91))
    rows += tuple((0, 1002+i, 0, 0, 0, 0, -1, 4, 100+i) for i in range(251))
    rows += ((1, 1000, 1, 2, 0, 0, -1, 2, 90),
             (2, 1000, 1, 2, 0, 0, -1, 5, 90),
             (2, 1253, 5, 2, 3, 0, -1, 10, 102))
    requests = (215, 5, 59, 77, 5, 0, -1, 216, 149, 0, 215, 15)
    actual, _ = _verify(rows, requests)
    assert actual == (255, 0, -1, 253, 0, 2, -1, -1, 254, 2, 255, -1)


def main():
    saved = []
    first, second = cases(1), cases(2)
    for suite in (first, second):
        assert type(suite) is dict and tuple(suite) == ('ordinary', 'adverse')
        for name, pair in suite.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert {r[0] for r in rows} == {0, 1, 2} and {r[5] for r in rows} == {0, 1}
            assert len({(r[0], r[1]) for r in rows}) == len(rows)
            assert first[name][0] != second[name][0] and first[name][1] != second[name][1]
            answer, expected = _verify(rows, requests)
            saved.append((answer, expected))
            assert special(rows, requests[::-1]) == expected[::-1]
            print(name, 'rows', len(rows), 'requests', len(requests), 'misses', answer.count(-1))
    _edges()
    assert first == cases(1) and second == cases(2)
    assert all(actual == expected for actual, expected in saved)
    print('ok')


if __name__ == '__main__':
    main()
