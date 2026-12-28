"""Contract and differential checks for the support board."""

from itertools import product

from workload import cases, compute, special


def reference(row):
    _, now, mode, priority, plan, desk, start, appointment, reminders = row
    if mode == 2:
        elapsed = now - start
        task = (2, 2, 4)[reminders]
        rank = 2 * int(elapsed >= 24 * 60)
        return task, 3, rank, 24 * 60 - elapsed
    if mode == 3:
        rank = 0
        if now >= appointment - 5:
            rank = 4
        if now >= appointment:
            rank = 5
        return 3, desk, rank, appointment - now
    allowance = (4 + mode * 4) * 60 // (2 ** (plan + priority))
    due = start + allowance
    rank = priority + 1
    if now >= due - 15:
        rank = 4
    if now >= due:
        rank = 5
    return mode, desk, rank, due - now


def compare(rows):
    expected = tuple(map(reference, rows))
    for answers in (tuple(map(compute, rows)), special(rows, ())):
        assert type(answers) is tuple and answers == expected
        assert all(type(answer) is tuple and len(answer) == 4 and
                   all(type(x) is int for x in answer) for answer in answers)
    return answers


def check_feed(rows):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    previous = {}
    reprioritized = changed_mode = False
    for row in rows:
        assert type(row) is tuple and len(row) == 9
        assert all(type(x) is int and -(2**30) <= x < 2**30 for x in row)
        ticket, now, mode, priority, plan, desk, anchor, booked, reminders = row
        assert mode in range(4) and priority in range(4)
        assert plan in range(2) and desk in range(3) and reminders in range(3)
        assert anchor <= now and (mode == 3 or booked == 0)
        assert mode == 2 or reminders == 0
        if ticket in previous:
            old = previous[ticket]
            assert old[1] + 5 == now and old[4:6] == row[4:6]
            changed_mode |= old[2] != mode
            reprioritized |= old[3] != priority
        previous[ticket] = row
    assert changed_mode and reprioritized
    assert {r[2] for r in rows} == {0, 1, 2, 3}
    return compare(rows)


def edge_rows():
    # Just before, at and after each threshold in every plan and priority.
    for mode, priority, plan, desk in product(range(4), range(4), range(2), range(3)):
        for remaining in (-30, -1, 0, 1, 4, 5, 6, 14, 15, 16, 45):
            now = 2000
            if mode < 2:
                duration = (240, 480)[mode] >> (priority + plan)
                if remaining <= duration:
                    start = now + remaining - duration
                    yield 1, now, mode, priority, plan, desk, start, 0, 0
            elif mode == 2:
                for count in range(3):
                    yield 2, now, 2, priority, plan, desk, now + remaining - 1440, 0, count
            else:
                yield 3, now, 3, priority, plan, desk, 0, now + remaining, 0


def main():
    held = []
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and tuple(sample) == ('ordinary', 'adverse')
        assert sample == cases(seed)
        for pair in sample.values():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert type(requests) is tuple and requests == ()
            held.append((rows, check_feed(rows)))
    assert held[0][0] != held[2][0] and held[1][0] != held[3][0]
    edges = tuple(edge_rows())
    for start in range(0, len(edges), 512):
        compare(edges[start:start + 512])
    before = (7, 105, 0, 1, 0, 2, 0, 0, 0)
    after = (7, 110, 0, 2, 0, 2, 0, 0, 0)
    assert compare((before, after, before)) == ((0, 2, 4, 15), (0, 2, 5, -50),
                                               (0, 2, 4, 15))
    for rows, saved in reversed(held):
        assert saved == compare(rows)
    print('ok')


if __name__ == '__main__':
    main()
