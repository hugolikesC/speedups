"""Differential checks for online composition and bounded retention."""

from random import Random

from kernel import make


def _direct(score, post, fields, k, items):
    if fields is None:
        values = tuple(post(score(item)) for item in items)
    else:
        values = tuple(post(score(item, fields.__getitem__)) for item in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _exact(actual, expected):
    assert type(actual) is tuple
    assert all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)


def _bounds(engine, capacity):
    sources = engine._source.data
    assert len(sources) <= capacity and len(engine._middle.data) <= capacity
    watched = [x for group in engine._dependencies.values() for x in group]
    assert len(watched) == len(set(watched)) and set(watched) <= sources.keys()
    if engine._previous is not None:
        assert len(engine._previous) <= capacity
        assert set(engine._previous) <= sources.keys()
        assert len(engine._reply) <= capacity
    if not capacity:
        assert engine._previous is engine._reply is None
        assert engine._weak == engine._pause == 0


def _run(score, post, initial, k, capacity, frames, saved):
    given = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = make(score, post, given, k, capacity)
    assert given == initial
    if given:
        given.clear()  # The engine must already have taken a private copy.
    count = 0
    for items, changes in frames:
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = _direct(score, post, fields, k, items)
        result = engine.apply(items, changes)
        assert items == old_items and changes == old_changes
        _exact(result, expected)
        _bounds(engine, capacity)
        saved.append((result, expected))
        count += len(items)
    return count, engine


def _hand(saved):
    def points(x, read):
        if x == 0:
            return 7
        return x + read("hot" if read("route") else "cold")

    fields = {"route": 0, "hot": 4, "cold": -2}
    items = (1, 0, 4, 4)
    frames = ((items, {}), (items, {"hot": 6, "route": 1}),
              (items, {"route": 1, "cold": 10}), (items, {"route": 0}))
    for k, answers in (
        (None, ((-1, 3, 1, 1), (3, 3, 5, 5), (3, 3, 5, 5), (5, 3, 7, 7))),
        (2, ((1, 2), (2, 3), (2, 3), (2, 3))),
    ):
        _run(points, lambda v: v // 2, fields, k, 4, frames, saved)
        assert tuple(r for r, _ in saved[-4:]) == answers
    return 32


def _watched(x, read):
    if x % 7 == 0:
        return x
    if (x + read("choose")) % 3 == 0:
        return x * read("factor") + read("factor")
    offset = read("offset")
    return x - offset if offset > x else (x + read("bias")) % 11


def _plain(x):
    return x % 11 if x % 4 else -x


def _post(x):
    return x // 3 if x % 2 else 2 - x


def _randomized(saved):
    total = 0
    for seed in (1, 2):
        rng = Random(seed)
        big = 1 << 223
        pool = (-big, big, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9)
        for capacity in (0, 1, 7, 32, 128):
            for k in (None, 1, 3, 13):
                for score, initial in (
                    (_plain, None),
                    (_watched, {"choose": 0, "factor": -big, "bias": 8, "offset": 1}),
                ):
                    fields = initial.copy() if initial else {}
                    frames = []
                    for step, length in enumerate((0, 6, 19, 19, 68, 53, 8, 41, 41,
                                                   21, 0, 47, 65, 16, 12, 27)):
                        changes = {}
                        if initial and step % 5 == 0:
                            changes = {name: rng.choice(pool) for name in fields}
                        elif initial and step % 5 == 1:
                            changes = {"choose": fields["choose"]}
                        elif initial and step % 5 == 2:
                            changes = {"choose": fields["choose"] + 1}
                        elif initial and step % 5 == 3:
                            changes = {"offset": rng.choice(pool)}
                        fields.update(changes)
                        if step == 3:
                            items = frames[-1][0]
                        elif step == 8:
                            items = frames[-1][0][::-1]
                        else:
                            items = tuple(rng.choice(pool) if rng.randrange(3) == 0
                                          else rng.randrange(-60, 60)
                                          for _ in range(max(k or 0, length)))
                        frames.append((items, changes))
                    total += _run(score, _post, initial, k, capacity, frames, saved)[0]
    return total


def _periods(saved):
    total = 0
    for c in (1, 7, 31, 64, 65):
        for size in (max(1, c - 1), c, c + 1):
            # Disjoint alternating panels exercise the complementary tables.
            left = tuple(range(size))
            right = tuple(range(size, 2 * size))
            frames = ((left, {}), (right, {})) * 5
            n, engine = _run(lambda x: 3*x, _post, None, None, c, frames, saved)
            total += n
            assert set(engine._source.data) == set(range(c))
            assert set(engine._middle.data) == {3*x for x in range(c, min(2*c, 2*size))}

            # Unique sources, cyclic intermediate values and changing positions.
            frames = tuple((tuple(range(i, i + size)), {})
                           for i in range(0, 8 * size, size))
            n, engine = _run(lambda x: x % size, _post, None, min(2, size), c,
                             frames, saved)
            total += n
            assert len(engine._middle.data) == min(size, c)
    return total


def _edges(saved):
    total = 0
    frames = (((), {}), ((-1, -2, 0, -1), {}), ((), {}), ((4, 4), {}))
    total += _run(lambda x, read: x, _post, {}, None, 1, frames, saved)[0]

    # All ties in both the heap and full ordering paths.
    for k in (4, 128):
        total += _run(abs, lambda x: -10, None, k, 1,
                      ((tuple(range(128)), {}),) * 2, saved)[0]
        assert saved[-1][0] == tuple(range(k))

    # Empty frame edits must invalidate the earlier result.
    total += _run(_watched, _post, {"choose": 0, "factor": 3, "bias": 0, "offset": 1},
                  None, 100, (((3,), {}), ((), {"factor": 4}), ((3,), {})), saved)[0]

    # Nearly injective input followed by a sudden many-to-one phase.
    frames = tuple((tuple(range(i, i + 96)), {}) for i in range(0, 96 * 40, 96))
    score = lambda x: x if x < 96 * 20 else x % 4
    n, engine = _run(score, _post, None, None, 64, frames, saved)
    total += n
    assert set(range(4)) <= engine._middle.data.keys()
    return total


def main():
    saved = []
    total = _hand(saved) + _randomized(saved) + _periods(saved) + _edges(saved)
    assert total < 80000
    for actual, expected in saved:
        _exact(actual, expected)


if __name__ == "__main__":
    main()
