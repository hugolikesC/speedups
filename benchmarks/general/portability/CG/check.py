"""Check placement against independent geometry in rational arithmetic."""

from fractions import Fraction

from workload import cases, compute, special


class Indexed:
    """Allow only an in-range, nonnegative integer subscript."""
    __slots__ = ("fields",)
    __iter__ = None
    __hash__ = None

    def __init__(self, fields):
        self.fields = fields

    def __getitem__(self, i):
        assert type(i) is int and 0 <= i < 16
        return self.fields[i]

    def __eq__(self, other):
        raise AssertionError("unexpected comparison")


def reference(row):
    (px, py, dx, dy, paper_w, paper_h, dpi, left, top, right, bottom,
     edge, extra, back, rotate, scaling) = row
    margins = [left, top, right, bottom]
    if edge:
        margins[edge - 1 + 2 * back] += extra
    x0, y0 = margins[:2]
    x1, y1 = paper_w - margins[2], paper_h - margins[3]
    assert x0 < x1 and y0 < y1
    w, h = Fraction(px * dpi, dx), Fraction(py * dpi, dy)
    upright = min((x1 - x0) / w, (y1 - y0) / h)
    sideways = min((x1 - x0) / h, (y1 - y0) / w)
    if rotate == 2:
        rotate = int(sideways > upright)
    if rotate:
        w, h = h, w
    ratio = sideways if rotate else upright
    factor = (1, min(1, ratio), ratio)[scaling]
    w, h = max(1, int(w * factor)), max(1, int(h * factor))
    x, y = (x0 + x1 - w) // 2, (y0 + y1 - h) // 2
    across = x < x0 or x + w > x1
    down = y < y0 or y + h > y1
    return rotate, x, y, w, h, int(across) | (int(down) << 1)


def check(rows, requests):
    assert type(rows) is tuple and 128 <= len(rows) <= 768
    assert type(requests) is tuple and requests == ()
    expected = []
    for row in rows:
        assert type(row) is tuple and len(row) == 16
        assert all(type(v) is int and -(1 << 30) <= v < (1 << 30) for v in row)
        assert min(row[:7]) > 0 and min(row[7:11]) >= 0 and row[12] >= 0
        assert row[11] in (0, 1, 2) and row[13] in (0, 1)
        assert row[14] in (0, 1, 2) and row[15] in (0, 1, 2)
        answer = reference(row)
        expected.append(answer)
        for actual in (compute(row), compute(Indexed(row))):
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == answer
    actual = special(rows, requests)
    assert type(actual) is tuple and actual == tuple(expected)
    assert all(type(r) is tuple and all(type(v) is int for v in r) for r in actual)
    return actual, tuple(expected)


def boundaries():
    # Odd overflow, square ties, separate axis resolutions and tiny rasters.
    profiles = (
        (11, 8, 1, 1, 10, 10, 1, 1, 2, 1, 1),
        (4, 4, 100, 100, 12, 10, 100, 1, 1, 1, 1),
        (1200, 800, 600, 200, 6, 4, 1, 0, 0, 0, 0),
        (1, 980, 600, 100, 5, 5, 100, 1, 1, 1, 1),
        (10, 17, 3, 5, 15, 10, 3, 2, 1, 3, 0),
        (1000000000, 9, 1000000000, 7, 7, 11, 1200, 1, 2, 2, 3),
    )
    assert compute(profiles[0] + (0, 0, 0, 0, 0)) == (0, -1, 1, 11, 8, 3)
    assert compute(profiles[1] + (1, 2, 0, 0, 1)) == (0, 5, 3, 4, 4, 0)
    assert compute(profiles[1] + (1, 2, 1, 0, 1)) == (0, 3, 3, 4, 4, 0)
    assert compute(profiles[2] + (0, 0, 0, 2, 2)) == (1, 0, 0, 6, 3, 0)
    return tuple(p + (edge, 2 if edge else 0, face, rotate, scale)
                 for p in profiles for edge in range(3) for face in range(2)
                 for rotate in range(3) for scale in range(3))


def main():
    saved = []
    first = {}
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, pair in batch.items():
            assert type(pair) is tuple and len(pair) == 2 and pair != first.get(name)
            rows, requests = pair
            for field in (11, 14, 15):
                assert {r[field] for r in rows} == {0, 1, 2}
            saved.append(check(rows, requests))
            print(seed, name, len(rows), "pages checked")
        first = batch
    edge_rows = boundaries()
    saved.append(check(edge_rows, ()))
    saved.append(check(edge_rows[::-1], ()))
    assert all(actual == expected for actual, expected in saved)
    print("Passed", len(edge_rows), "edge cases in both orders.")


if __name__ == "__main__":
    main()
