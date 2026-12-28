"""Check complete previews against an enumeration of feasible meeting starts."""

from itertools import product

from workload import cases, compute, special


def reference(row):
    (start, minutes, people, remote, layout, board, left, right,
     standard, workshop, camera, whiteboard) = row
    before, after = ((0, 0), (10, 5))[layout]
    remaining = (standard, workshop)[layout] - people
    valid = [t for t in range(left, right, 5)
             if t - before >= left and t + minutes + after <= right]
    faults = (remaining < 0, remote > 0 and camera == 0,
              board > whiteboard, start not in valid)
    mask = sum(2**i for i, bad in enumerate(faults) if bad)
    suggested = -1
    if valid and not any(faults[:3]):
        suggested = min(valid, key=lambda t: abs(t - start))
    return mask, remaining, start - before, start + minutes + after, suggested


def verify(rows):
    expected = tuple(reference(row) for row in rows)
    for replies in (tuple(map(compute, rows)), special(rows, ())):
        assert type(replies) is tuple and replies == expected
        for reply in replies:
            assert type(reply) is tuple and len(reply) == 5
            assert all(type(v) is int for v in reply)
    return expected


def validate(row):
    assert type(row) is tuple and len(row) == 12
    assert all(type(x) is int and -(1 << 30) <= x < (1 << 30) for x in row)
    s, d, p, r, layout, board, lo, hi, normal, arranged, camera, marker = row
    assert 480 <= s and s + d <= 1080 and s % 5 == 0
    assert 15 <= d <= 120 and d % 15 == 0
    assert p >= 1 and r >= 0 and 1 <= arranged <= normal
    assert 480 <= lo < hi <= 1080 and lo % 5 == hi % 5 == 0
    assert all(x in (0, 1) for x in (layout, board, camera, marker))


def main():
    saved = []
    for seed in (1, 2):
        sample = cases(seed)
        assert list(sample) == ["ordinary", "adverse"] and sample == cases(seed)
        for rows, requests in sample.values():
            assert type(rows) is tuple and 128 <= len(rows) <= 768
            assert type(requests) is tuple and requests == ()
            for row in rows:
                validate(row)
            expected = verify(rows)
            saved.append((special(rows, ()), expected))
            assert len(set(expected)) > 1
            assert special(rows[::-1], ()) == expected[::-1]
    assert all(cases(1)[key] != cases(2)[key] for key in ("ordinary", "adverse"))

    # An exact fit, a window five minutes too short, moves both ways and
    # conflicts at the edges of the working day.
    gaps = ((590, 665), (590, 660), (620, 750), (480, 600), (480, 1080))
    rows = tuple((s, 60, p, remote, layout, board, lo, hi, 9, 6, camera, whiteboard)
                 for s, p, (lo, hi) in product((480, 600, 1020), (6, 7, 10), gaps)
                 for remote, layout, board, camera, whiteboard in product((0, 1), repeat=5))
    replies = verify(rows)
    assert set(answer[0] for answer in replies) == set(range(16))
    verify((rows[0], rows[-1], rows[0]))
    verify(())
    assert all(old == expected for old, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
