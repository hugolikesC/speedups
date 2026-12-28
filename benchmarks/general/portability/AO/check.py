"""Check page placements against an independent rational scaling model."""

from fractions import Fraction
from itertools import product
from math import ceil, floor

from workload import cases, compute, special


def reference(row):
    frame, x, y, w, h, pad, caption, iw, ih, turn, fill, pan_x, pan_y = row
    if turn:
        iw, ih = ih, iw
    w -= 2 * pad
    h -= 2 * pad + caption
    scale = (max if fill else min)(Fraction(w, iw), Fraction(h, ih))
    rounding = ceil if fill else floor
    dw = max(1, rounding(scale * iw))
    dh = max(1, rounding(scale * ih))
    if fill:
        x -= floor(Fraction((dw - w) * pan_x, 1000))
        y -= floor(Fraction((dh - h) * pan_y, 1000))
    else:
        x += (w - dw) // 2
        y += (h - dh) // 2
    return frame, x + pad, y + pad, dw, dh


def check(rows, requests):
    assert type(rows) is tuple and type(requests) is tuple and requests == ()
    for row in rows:
        assert type(row) is tuple and len(row) == 13
        assert all(type(v) is int and 0 <= v < 2**30 for v in row)
        assert row[3] > 2 * row[5] and row[4] > 2 * row[5] + row[6]
        assert row[7] and row[8] and row[9] in (0, 1) and row[10] in (0, 1)
        assert row[11] <= 1000 and row[12] <= 1000
    want = tuple(map(reference, rows))
    for got in (tuple(map(compute, rows)), special(rows, requests)):
        assert type(got) is tuple and got == want
        for reply in got:
            assert type(reply) is tuple and len(reply) == 5
            assert all(type(v) is int for v in reply)
    return want


def main():
    prior = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, pair in jobs.items():
            assert type(pair) is tuple and len(pair) == 2
            rows, requests = pair
            assert len(rows) == 720 and len({row[0] for row in rows}) == 240
            active = {row[0] for row in rows[240:]}
            assert len(active) == (6 if name == "ordinary" else 240)
            assert {row[10] for row in rows} == {0, 1}
            assert {row[9] for row in rows} == {0, 1}
            want = check(rows, requests)
            assert any(want[i] != want[rows[i][0]] for i in range(240, len(rows)))
            assert special(rows[::-1], ()) == want[::-1]
            if prior is not None:
                assert prior[name] != pair
        assert jobs == cases(seed)
        prior = jobs

    sample = (7, 100, 200, 440, 340, 20, 100, 3, 2, 0, 1, 500, 500)
    assert compute(sample) == (7, 120, 187, 400, 267)
    # Reuse a frame ID across edits, including exact fits, extreme aspect
    # ratios, odd leftover space, one-unit openings and both pan endpoints.
    sizes = ((1, 1), (1, 1000), (1000, 1), (6, 4), (7, 5))
    rows = tuple((8, 0, 0, w + 4, h + 5, 2, 1, iw, ih, turn, fill, px, py)
                 for (w, h), (iw, ih), turn, fill, px, py in
                 product(sizes, sizes, (0, 1), (0, 1), (0, 500, 1000), (0, 500, 1000)))
    check(rows[:450] + (sample, sample), ())
    check(rows[450:] + (sample, rows[0]), ())
    print("Both cases passed on both seeds, along with the layout edge cases.")


if __name__ == "__main__":
    main()
