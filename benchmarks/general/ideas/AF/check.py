"""Bounded independent checks of the region proof and admission policy."""

from experiment import Regions, _join, canvas, freight, paragraph, stream


def contains(box, x, y):
    a, b, c, d, _ = box
    return a <= x < b and c <= y < d


def joins():
    spans = [(a, b) for b in range(1, 4) for a in range(b)]
    boxes = [u + v + (0,) for u in spans for v in spans]
    points = [(x, y) for x in range(3) for y in range(3)]
    for old in boxes:
        for new in boxes:
            for x, y in points:
                if not contains(new, x, y):
                    continue
                assert _join(old, new[:4] + (1,), x, y) is None
                result = _join(old, new, x, y)
                if result is not None:
                    assert contains(result, x, y)
                    for a, b in points:
                        if contains(result, a, b):
                            assert contains(old, a, b) or contains(new, a, b)


def corner(x, y):
    if x < 10:
        return 0 if y < 3 else 1
    return 0 if y < 6 else 2


def branches():
    engine = Regions(corner)
    assert [engine(x, y) for x, y in ((0, 0), (10, 1), (0, 4))] == [0, 0, 1]
    assert engine.joins == 1
    for fuse in (False, True):
        for active in (False, True):
            engine = Regions(corner, fuse, active)
            values = (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 2**32 - 1)
            for x in values:
                for y in reversed(values):
                    assert engine(x, y) == corner(x, y)
                    assert len(engine.boxes) <= 2
                    for box in engine.boxes:
                        for i in values:
                            for j in values:
                                if contains(box, i, j):
                                    assert box[4] == corner(i, j)

    # Eight fresh active codes trigger suspension. Learning must resume.
    engine = Regions(corner)
    for _ in range(8):
        assert engine(0, 4) == 1
    for _ in range(34):
        assert engine(0, 0) == 0
    assert (engine.skips, engine.traces, engine.hits) == (32, 9, 1)


def workloads():
    for name, make in (("canvas", canvas), ("paragraph", paragraph),
                       ("freight", freight)):
        rows = list(stream(name))
        assert len({(x, y) for _, x, y in rows}) == 2048
        assert sorted(rows) == sorted(stream(name, True))
        assert len({key for key, _, _ in rows}) == 1024
        program = make()
        expected = [(key, program(x, y)) for key, x, y in rows]
        assert sum(bool(code) for _, code in expected) == 16
        engine = Regions(program)
        actual = [(key, engine(x, y)) for key, x, y in rows]
        del engine
        assert actual == expected


if __name__ == "__main__":
    joins()
    branches()
    workloads()
    print("OK")
