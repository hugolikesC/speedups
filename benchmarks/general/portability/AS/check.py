"""Differential checks for the warehouse reconciliation workload."""

import workload


class _Indexed:
    __slots__ = ("values",)
    __iter__ = None
    __hash__ = None

    def __init__(self, row):
        self.values = row

    def __getitem__(self, key):
        assert type(key) is int and 0 <= key < 13
        return self.values[key]


def _reference(row):
    (_, _, _, _, size, request, _, status, boxes, loose,
     arrivals, singles, damaged) = row
    reserve = request if status == 0 else 0
    debit = boxes * size + loose if status in (1, 2, 3) else 0
    counted = arrivals * size + singles if status in (2, 3) else 0
    pending = max(0, debit - counted) if status in (1, 2) else 0
    variance = counted + pending - debit
    return reserve, debit, pending, counted - damaged, damaged, variance


def _check(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and not requests
    for row in rows:
        assert type(row) is tuple and len(row) == 13
        assert all(type(x) is int and -(1 << 30) <= x < 1 << 30 for x in row)
        assert row[1] != row[2] and row[6] > 0 and row[7] in range(5)
        size = row[4]
        assert size > 0 and all(x >= 0 for x in row[8:])
        assert row[9] < size and row[11] < size
        assert 0 <= row[8] * size + row[9] <= row[5]
        assert row[12] <= row[10] * size + row[11]
        if row[7] not in (2, 3):
            assert row[10:] == (0, 0, 0)
    reference = tuple(map(_reference, rows))
    for answers in (tuple(map(workload.compute, rows)),
                    tuple(workload.compute(_Indexed(r)) for r in rows),
                    workload.special(rows, requests)):
        assert type(answers) is tuple and answers == reference
        for answer in answers:
            assert type(answer) is tuple and len(answer) == 6
            assert all(type(v) is int for v in answer)
    return reference


def _edges():
    prefix = (42, 1, 2, 125, 8, 27)
    examples = (
        ((1, 0, 2, 0, 0, 0, 0), (27, 0, 0, 0, 0, 0)),
        ((2, 1, 3, 2, 0, 0, 0), (0, 26, 26, 0, 0, 0)),
        ((3, 2, 3, 2, 2, 5, 1), (0, 26, 5, 20, 1, 0)),
        ((4, 2, 3, 2, 3, 5, 0), (0, 26, 0, 29, 0, 3)),
        ((5, 3, 3, 2, 2, 5, 1), (0, 26, 0, 20, 1, -5)),
        ((1, 4, 1, 0, 0, 0, 0), (0, 0, 0, 0, 0, 0)),
    )
    rows = []
    for suffix, expected in examples:
        row = prefix + suffix
        assert _reference(row) == expected
        rows.append(row)
    for pack in (1, 6, 24):
        for sent in (1, pack, 2 * pack + 1):
            for total in (0, sent - 1, sent, sent + 1):
                for damaged in (0, total):
                    for status in (2, 3):
                        rows.append((len(rows), 0, 1, 10, pack, sent, 1, status)
                                    + divmod(sent, pack) + divmod(total, pack)
                                    + (damaged,))
    _check(tuple(rows), ())
    _check(tuple(reversed(rows)), ())


def main():
    _edges()
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert pair != previous.get(name)
            previous[name] = pair
            saved = workload.special(rows, requests)
            expected = _check(rows, requests)
            assert saved == expected
            stages = {r[7] for r in rows}
            assert stages == set(range(5))
            if name == "ordinary":
                assert any(a[0] == b[0] and a[7] == b[7] == 2
                           and a[10:12] > b[10:12] for a, b in zip(rows, rows[1:]))
            else:
                assert len({r[0] for r in rows}) == len(rows)
            print(seed, name, len(rows))
    print("ok")


if __name__ == "__main__":
    main()
