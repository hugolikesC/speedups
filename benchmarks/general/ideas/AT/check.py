"""Check callbacks and checkpoint content against a closed-form process."""

from itertools import combinations_with_replacement

from experiment import Direct, Exact, Shared


def formula(key, t):
    return key, t, (key + 1) * t * (t + 1) // 2


def requests(slots):
    yield 0, ()
    yield 0, (0,)
    yield 0, (0, 0)
    for edge in (slots, 2 * slots, 4 * slots):
        yield 0, (edge - 1,)
        yield 0, (edge + 2,)  # The old frontier can lie between new grid points.
        yield 0, (edge - 1, edge, edge, edge + 1)
    for size in range(4):
        for points in combinations_with_replacement(range(8), size):
            yield 0, points
    yield 0, (0, 257)
    yield 0, (127, 255, 255, 257)
    for key in (1, 0, 1, 2, 0, 2, 3, 3, 0, 0, 2, 2):
        yield key, (3, 8, 16, 31, 32, 64)
    yield 2, tuple(range(80))


def check(slots):
    actual = [0, 0]

    def start(key):
        actual[0] += 1
        return key, 0, 0

    def step(key, i, state):
        actual[1] += 1
        assert state == formula(key, i)
        return key, i + 1, state[2] + (key + 1) * (i + 1)

    grid = Shared(start, step, lanes=2, slots=slots)
    exact = Exact(start, step, 2 * (slots + 2))
    direct = Direct(start, step)
    saved = []
    evictions = 0
    for key, points in requests(slots):
        expected = tuple(formula(key, t) for t in points)
        for method in (direct, exact, grid):
            actual[:] = [0, 0]
            reply = method.sample(key, points)
            assert type(reply) is tuple and reply == expected
            assert actual == [method.cost["starts"], method.cost["steps"]]
            assert actual[1] <= (points[-1] if points else 0)
            saved.append((reply, expected))
        evictions += grid.cost["evictions"]
        assert sum(map(len, exact.memo.values())) == exact.used <= exact.budget
        for lane, row in enumerate(grid.rows):
            if row is None:
                continue
            assert row.key % 2 == lane
            assert row.tip == formula(row.key, row.high)
            assert row.cursor == formula(row.key, row.last)
            assert len(row.grid) == 1 + (row.high >> row.shift) <= slots
            assert all(value == formula(row.key, i << row.shift)
                       for i, value in enumerate(row.grid))
    assert evictions > 0
    del method, grid, direct, exact, row
    assert all(reply == expected for reply, expected in saved)
    return len(saved)


if __name__ == "__main__":
    print(sum(check(slots) for slots in (2, 4, 8, 16, 32)), "replies checked")
