"""Adversarial checks for comparison recording and joins."""

from itertools import product
from operator import eq, ge, gt, le, lt, ne

from experiment import Reuse


def verify(fn, points):
    # Also check every point of this small domain inside every learned region.
    engine = Reuse(fn, pause=False)
    expected = {p: fn(*p) for p in points}
    for p in points + points[::-1]:
        value = engine(*p)
        assert value == expected[p]
        assert all(lo <= x < hi for x, (lo, hi) in zip(p, engine.box))
        for q, answer in expected.items():
            if all(lo <= x < hi for x, (lo, hi) in zip(q, engine.box)):
                assert value == answer


def comparisons():
    for c in (-10**400, -1, 0, 10**400):
        points = [(c + d,) for d in (-2, 1, -1, 2, 0)]
        for op in (lt, le, gt, ge, eq, ne):
            verify(lambda x: int(op(x, c)), points)
            verify(lambda x: int(op(c, x)), points)

    def decision(x, y):
        cut = -1 if y < 0 else 2
        if x >= cut:
            return int(1 != y)
        if 0 > y:
            return int(-3 < x <= 0)
        return int(y > 2 or x == 0)

    grid = list(product(range(-4, 5), repeat=2))
    verify(decision, grid)
    verify(decision, grid[::2] + grid[1::2])


def boundaries():
    def split(x, y):
        return int(y >= 1) if x < 0 else int(y < 0)

    for p, q in (((-1, 0), (0, 0)), ((0, 0), (-1, 0))):
        f = Reuse(split)
        assert f(*p) == f(*q) == f(*p) == 0
        assert f.joins == f.hits == 1 and f.box[1] == (0, 1)
        assert f(0, -1) == 1

    gap = Reuse(lambda x: int(x == 0))
    assert [gap(x) for x in (-1, 1, 0)] == [0, 0, 1]
    assert gap.joins == 0
    diagonal = Reuse(lambda x, y: int((x < 0) == (y < 0)))
    assert [diagonal(*p) for p in ((-1, -1), (1, 1), (1, -1))] == [1, 1, 0]
    assert diagonal.joins == 0


def lifecycle():
    a = Reuse(lambda x: (int(x < 0), int(x >= 4)))
    b = Reuse(lambda x: int(x > 0))
    saved = []
    for i in range(20):
        x = 6 if i % 2 else -3
        saved.append(a(x))
        assert b(x) == int(x > 0)
    assert a.box is a.answer is None and (a.traces, a.skips) == (3, 17)
    assert a(0) == a(1) == (0, 0) and a.hits == 1
    del a, b
    assert saved == [(1, 0), (0, 1)] * 10


if __name__ == "__main__":
    comparisons()
    boundaries()
    lifecycle()
    print("OK")
