"""Verify the catalog planner without an optimization engine."""

from collections import Counter

from workload import cases, compute, special


class Fields:
    """Expose only nonnegative, plain integer indexing."""
    __slots__ = ('_data',)
    __iter__ = None
    __hash__ = None

    def __init__(self, data):
        self._data = data

    def __getitem__(self, index):
        assert type(index) is int and 0 <= index < 13
        return self._data[index]


def reference(row):
    (_, mode, attention, stars, mark, w, h, orient, pw, ph,
     revision, rendered, local) = row
    if rendered == revision or (mark == -1 and attention == 0):
        return (0, 0, 0, 0)
    rank = (1, 13, 25)[attention] + stars
    if mark == 1:
        rank += 6
    if orient in (5, 6, 7, 8):
        w, h, pw, ph = h, w, ph, pw
    if mode == 0:
        side = min(w, h, 256)
        target = (side, side)
    elif mode == 1:
        target = (max(1, min(w, 1920, w * 1080 // h)),
                  max(1, min(h, 1080, h * 1920 // w)))
    else:
        target = (w, h)
    source = 3 - local
    if mode in (0, 1) and not revision and pw >= target[0] and ph >= target[1]:
        source = 1
    return (source, rank, *target)


def validate(rows):
    answers = special(rows, ())
    assert type(answers) is tuple and len(answers) == len(rows)
    for row, actual in zip(rows, answers):
        assert type(row) is tuple and len(row) == 13
        assert all(type(v) is int and -(1 << 30) <= v < 1 << 30 for v in row)
        assert row[0] >= 0 and row[1] in range(3) and row[2] in range(3)
        assert row[3] in range(6) and row[4] in (-1, 0, 1)
        assert min(row[5:7]) >= 1 and row[7] in range(1, 9)
        assert row[8:10] == (0, 0) or (0 < row[8] <= row[5] and 0 < row[9] <= row[6])
        assert row[10] >= 0 and -1 <= row[11] <= row[10] and row[12] in (0, 1)
        expected = reference(row)
        for answer in (actual, compute(Fields(row))):
            assert type(answer) is tuple and all(type(v) is int for v in answer)
            assert answer == expected, (row, answer, expected)
    return answers


def edges():
    # The same photograph moves from prefetch to explicit inspection.
    photo = (5, 1, 4000, 3000, 6, 1440, 1080, 0, -1, 0)
    sample = ((9, 0, 0) + photo, (9, 1, 2) + photo, (9, 2, 2) + photo)
    assert tuple(map(compute, sample)) == (
        (1, 12, 256, 256), (1, 36, 810, 1080), (3, 36, 3000, 4000))
    rows = []
    for w, h, pw, ph in ((1, 5000, 0, 0), (5000, 1, 0, 0), (300, 120, 120, 120),
                          (1920, 1080, 1920, 1080), (3840, 2160, 1920, 1079),
                          (4000, 3000, 1080, 810), (4000, 3000, 1079, 810)):
        for mode in range(3):
            for orientation in range(1, 9):
                for a, mark, rev, cached, local in (
                        (0, -1, 0, -1, 1), (1, -1, 0, -1, 0), (2, 0, 1, 0, 1),
                        (2, 1, 2, 2, 0)):
                    rows.append((0, mode, a, 0, mark, w, h, orientation, pw, ph,
                                 rev, cached, local))
    result = validate(tuple(rows))
    assert validate(tuple(reversed(rows))) == result[::-1]


def main():
    edges()
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert cases(seed) == jobs
        for name, pair in jobs.items():
            assert type(pair) is tuple
            rows, requests = pair
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and requests == ()
            assert {r[1] for r in rows} == {0, 1, 2}
            answers = validate(rows)
            saved.append((rows, answers))
            sources = Counter(a[0] for a in answers)
            assert len({a[1] for a in answers}) > 1
            if name == 'ordinary':
                waiting = {r[0]: a for r, a in zip(rows, answers)
                           if r[1:3] == (0, 0) and a[0] != 0}
                assert waiting
                for r, a in zip(rows, answers):
                    if r[1:3] == (0, 1) and r[0] in waiting:
                        action, priority, w, h = waiting.pop(r[0])
                        assert a == (action, priority + 12, w, h)
                assert not waiting
            else:
                assert all(r[11] == -1 for r in rows)
            print(seed, name, len(rows), 'action counts', sorted(sources.items()))
    assert saved[0][0] != saved[2][0] and saved[1][0] != saved[3][0]
    for rows, answers in reversed(saved):
        assert special(rows, ()) == answers
    print('All catalog checks passed.')


if __name__ == '__main__':
    main()
