"""Check first receipts using independent clock conversion and linear lookup."""

from workload import cases, project, special


def reference_slot(row):
    room, day, hour, minute, mode, offset, _, _ = row
    if mode == 1 and hour == 12:
        hour = 0
    elif mode == 2 and hour != 12:
        hour += 12
    hours, minutes = divmod(minute - offset, 60)
    return ((24 * day + hour + hours) * 60 + minutes, room)


def verify(rows, requests):
    assert type(rows) is tuple and 256 <= len(rows) <= 2048
    assert type(requests) is tuple and 12 <= len(requests) <= 96
    assert len(rows) * len(requests) <= 120000
    assert all(type(w) is int and -(1 << 30) <= w < (1 << 30) for w in requests)
    slots = []
    for row in rows:
        assert type(row) is tuple and len(row) == 8
        assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
        room, day, hour, minute, mode, offset, duration, source = row
        assert 1 <= room < 1000 and -365 <= day <= 365
        assert mode in (0, 1, 2) and 0 <= minute < 60
        assert (1 <= hour <= 12) if mode else (0 <= hour <= 23)
        assert -840 <= offset <= 840 and duration > 0 and source in (0, 1)
        slot = reference_slot(row)
        key = project(row)
        assert type(key) is int and divmod(key, 1000) == slot
        slots.append(slot)
    assert len(set(slots)) < len(slots)
    expected = []
    for request in requests:
        wanted = divmod(request, 1000)
        expected.append(next((i for i, slot in enumerate(slots) if slot == wanted), -1))
    result = special(rows, requests)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == tuple(expected)
    return result


def boundaries():
    # The first two rows describe the same start across a day boundary.
    rows = (
        (101, 0, 12, 0, 1, 330, 30, 0),
        (101, -1, 18, 30, 0, 0, 45, 1),
        (101, 0, 12, 0, 2, 330, 30, 0),
        (102, 0, 6, 30, 0, 0, 30, 1),
        (101, 0, 12, 0, 0, 330, 45, 0),
        (101, 0, 11, 45, 2, -60, 30, 0),
        (101, 1, 0, 45, 0, 0, 30, 1),
        (103, 1, 1, 15, 1, 345, 60, 0),
    ) + tuple((200 + i % 20, 3, i // 20, 0, 0, 0, 30, 1) for i in range(248))
    wanted = (390102, -329899, 390101, 1485101, 1170103, 390103) * 2
    saved = verify(rows, wanted)
    verify(rows[::-1], wanted[::-1])
    verify(rows, (390101,) * 6 + (390102,) * 6)
    verify(rows, (390103,) * 6 + (390104,) * 6)
    assert saved == (3, 0, 2, 5, 7, -1) * 2


def main():
    boundaries()
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == cases(seed)
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            if previous is not None:
                assert rows != previous[name][0] and requests != previous[name][1]
            assert {row[4] for row in rows} == {0, 1, 2}
            assert {row[7] for row in rows} == {0, 1}
            answer = verify(rows, requests)
            assert len(set(requests)) > 1 and answer.count(-1) == 1
            print(seed, name, len(rows), 'rows', len(requests), 'requests')
        previous = jobs
    print('All checks passed')


if __name__ == '__main__':
    main()
