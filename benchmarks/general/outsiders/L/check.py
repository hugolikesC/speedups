"""Compare complete replies with a tile-by-tile drawing of each panel."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def exact(got, expected):
    assert type(got) is type(expected), (type(got), type(expected))
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for actual, want in zip(got, expected):
            exact(actual, want)
    else:
        assert got == expected, (got, expected)


def compare(target, payload, expected):
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    assert len(repr(expected).encode("ascii")) <= 1 << 20
    for method in (target.direct, target.strong, target.optimized, special):
        exact(method(payload), expected)


def draw_panel(payload, height, strips):
    kind, colors, rows, points = payload
    assert kind == "load" and type(colors) is int
    assert type(rows) is type(points) is tuple
    assert all(type(y) is int and 0 <= y < height for y in points)
    grid = [[] for _ in range(height)]
    widths = []
    previous_top = height
    for row in rows:
        assert type(row) is tuple and all(type(n) is int for n in row)
        glaze, bottom, top, width = row
        assert 0 <= glaze < colors and 0 <= bottom < top <= height
        if bottom == 0:
            assert previous_top == height and 3 <= width <= 10
            widths.append(width)
        else:
            assert bottom == previous_top and width == widths[-1]
        for y in range(bottom, top):
            grid[y].extend([glaze] * width)
        previous_top = top
    assert previous_top == height and len(widths) == strips
    assert all(len(line) == sum(widths) for line in grid)
    return tuple(tuple(grid[y].count(c) for c in range(colors)) for y in points)


def edges(target):
    # Adjacent color changes, coincident cuts, overlap and one unused group.
    rows = ((0, 2, 4, 3), (1, 4, 5, 3), (2, 5, 9, 3),
            (1, 2, 5, 6), (0, 5, 9, 6), (1, 2, 5, 1), (1, 8, 9, 2))
    points = (4, 2, 5, 8, 1, 3, 9, 4, 5, 8)
    expected = ((0, 10, 0, 0), (3, 7, 0, 0), (6, 0, 3, 0),
                (6, 2, 3, 0), (0, 0, 0, 0), (3, 7, 0, 0),
                (0, 0, 0, 0), (0, 10, 0, 0), (6, 0, 3, 0), (6, 2, 3, 0))
    for count in (0, 1, 3, len(points)):
        compare(target, ("load", 4, rows, points[:count]), expected[:count])
    # Scale every coordinate without changing the incidence relation.
    factor = 10**6
    scaled = tuple((c, lo * factor, hi * factor, w) for c, lo, hi, w in rows)
    for order in (scaled, scaled[::-1]):
        compare(target, ("load", 4, order, tuple(y * factor for y in points)), expected)
    compare(target, ("load", 4, rows[::-1], points), expected)
    compare(target, ("load", 3, (), points), ((0, 0, 0),) * len(points))


def main(path):
    spec = spec_from_file_location("panel_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, height, strips in (("ordinary", 72, 10), ("adverse", 288, 16)):
            payload = jobs[name]
            assert type(payload) is tuple
            exact(cases(seed)[name], payload)
            if previous is not None:
                assert payload != previous[name]
            expected = draw_panel(payload, height, strips)
            compare(target, payload, expected)
            points = payload[3]
            compare(target, payload[:3] + (points[:3],), expected[:3])
            print(seed, name, len(payload[2]), "rectangles,", len(points), "courses")
        previous = jobs
    edges(target)
    print("Full typed replies and boundary checks passed.")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -B check.py PATH_TO_TRIAL_PY")
    main(sys.argv[1])
