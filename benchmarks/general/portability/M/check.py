"""Cross-check tile planning against exact rational scaling."""

from fractions import Fraction

from workload import cases, compute, special


def reference(row):
    w, h, exif, turns, x, y, r, b, edit, pw, ph, online, bw, bh, _ = row
    crop = (x, y, r, b) != (0, 0, 0, 0)
    size = (r - x, b - y) if crop else (w, h)
    preview = (pw, ph)
    if exif in (5, 6, 7, 8):
        size, preview = size[::-1], preview[::-1]
    for _ in range(turns):
        size, preview = size[::-1], preview[::-1]
    scale = min(Fraction(1), Fraction(bw, size[0]), Fraction(bh, size[1]))
    target = tuple(max(1, int(length * scale)) for length in size)
    usable = not (crop or edit) and pw > 0
    if usable and all(p >= t for p, t in zip(preview, target)):
        source = 1
    elif online:
        source = 2
    else:
        source = 3 if usable else 0
    return size + target + (source,)


class IndexOnly:
    def __init__(self, row):
        self.fields = row

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 15
        return self.fields[i]

    def forbidden(self, *args):
        raise AssertionError("whole-row operation")

    __len__ = __iter__ = __eq__ = __hash__ = __bool__ = forbidden


def verify(rows):
    expected = tuple(map(reference, rows))
    for answers in (tuple(map(compute, rows)),
                    tuple(compute(IndexOnly(r)) for r in rows),
                    special(rows, ())):
        assert type(answers) is tuple and answers == expected
        for answer in answers:
            assert type(answer) is tuple and len(answer) == 5
            assert all(type(x) is int for x in answer)
    return expected


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and list(jobs) == ["ordinary", "adverse"]
    assert cases(seed) == jobs
    for case, payload in jobs.items():
        assert type(payload) is tuple and len(payload) == 2
        rows, requests = payload
        assert type(requests) is tuple and requests == ()
        assert type(rows) is tuple and 128 <= len(rows) <= 768
        for row in rows:
            assert type(row) is tuple and len(row) == 15
            assert all(type(x) is int and 0 <= x < 2**30 for x in row)
            w, h, exif, turns, x, y, r, b, edit, pw, ph, online, bw, bh, day = row
            assert min(w, h, bw, bh) > 0 and 1 <= exif <= 8 and turns < 4
            assert (x, y, r, b) == (0, 0, 0, 0) or (x < r <= w and y < b <= h)
            assert (pw == ph == 0) or (0 < pw <= w and 0 < ph <= h)
            assert edit <= 1 and online <= 1 and 1 <= day <= 9
        assert sorted(r[-1] for r in rows) == [r[-1] for r in rows]
        answers = verify(rows)
        assert len(set(answers)) > 1
        print(seed, case, len(rows), "catalog rows verified")
    for day in range(1, 10):
        regular, busy = (tuple(r for r in rows if r[-1] == day) for rows, _ in jobs.values())
        assert 22 <= len(regular) <= 40 and busy[:len(regular)] == regular
        if day in (6, 8):
            assert len(busy) > len(regular) + 100
        else:
            assert busy == regular
    return jobs


def edges():
    example = (4032, 3024, 6, 0, 0, 0, 0, 0, 0, 512, 384, 1, 224, 168, 1)
    assert verify((example,)) == ((3024, 4032, 126, 168, 1),)
    rows = []
    for orientation in range(1, 9):
        for turns in range(4):
            for preview in ((0, 0), (400, 300), (200, 150), (199, 149)):
                for online in (0, 1):
                    for crop, edit in (((0, 0, 0, 0), 0), ((0, 0, 0, 0), 1),
                                       ((5, 9, 105, 229), 0), ((7, 3, 8, 4), 1)):
                        rows.append((400, 300, orientation, turns, *crop, edit,
                                     *preview, online, 200, 150, 1))
    limit = 2**30 - 1
    rows.extend(((1, limit, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 2),
                 (limit, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2),
                 (limit, limit-1, 8, 3, 0, 0, 0, 0, 0, 0, 0, 1, limit-1, limit, 2)))
    answers = verify(tuple(rows + rows[:2]))
    assert set(a[-1] for a in answers) == {0, 1, 2, 3}
    assert answers[:2] == answers[-2:]
    assert verify(()) == ()
    print(len(answers), "orientation, source and geometry edge rows verified")


def main():
    first, second = generated(1), generated(2)
    assert all(first[name] != second[name] for name in first)
    edges()


if __name__ == "__main__":
    main()
