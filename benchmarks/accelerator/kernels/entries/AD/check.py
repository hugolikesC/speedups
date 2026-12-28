"""Small differential checks for all combinations of the stream interface."""

from random import Random

import kernel


_BIG = 2**181 + 321


def _direct(score, post, fields, k, items):
    if fields is None:
        points = tuple(post(score(x)) for x in items)
    else:
        points = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return points
    return tuple(sorted(range(len(items)), key=lambda i: (-points[i], i))[:k])


def _bounds(engine, capacity):
    assert len(engine.values) <= capacity
    assert len(engine.posts) <= capacity
    if engine.fields is not None:
        assert engine.values.keys() == engine.deps.keys()
        for field, users in engine.users.items():
            assert users == {x for x, deps in engine.deps.items() if field in deps}
    frame = engine.frame
    if frame is not None:
        assert len(frame.items) <= capacity
        assert frame.keys == set(frame.items) <= engine.values.keys()
        if frame.heads is not None:
            assert len(frame.heads.heap) <= 2 * len(frame.keys)
            assert frame.heads.live.keys() == frame.keys
        if frame.buffer is not None:
            assert tuple(frame.buffer) == frame.answer


def _test(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied:
        # Later caller changes to the input dictionary must be irrelevant.
        supplied[next(iter(supplied))] += _BIG
    original = None if supplied is None else supplied.copy()
    saved = []
    for items, changes in frames:
        before = (tuple(list(items)), changes.copy())
        if fields is not None:
            fields.update(changes)
        expected = _direct(score, post, fields, k, items)
        actual = engine.apply(items, changes)
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected, (k, capacity, items, changes, expected, actual)
        assert supplied == original and (items, changes) == before
        _bounds(engine, capacity)
        saved.append((actual, expected, items, changes, before))
    for actual, expected, items, changes, before in saved:
        assert actual == expected and (items, changes) == before
    return tuple(entry[0] for entry in saved)


def _switch(x, read):
    if x == 0:
        return read("b" if read("select") else "a")
    return read(str(x))


def _hand():
    initial = {"select": 0, "a": 17, "b": 18, "1": 20, "2": 30, "3": 10, "4": 9}
    items = (0, 1, 2, 0, 3, 1, 2, 4, 3, 0, 2, 1, 4, 3, 0, 2)
    changes = (
        {}, {"select": 1}, {"a": 100}, {"b": 31}, {"4": 39},
        {"2": 10}, {"4": 29}, {"b": 11}, {"4": 39}, {"4": 29},
        {"3": 29}, {"b": -11, "1": 12, "2": -2, "3": 30, "4": 9}, {"b": 90},
    )
    frames = tuple((items, change) for change in changes)
    first = (2, 6, 10, 15)
    late = (0, 2, 3, 6)
    high = (0, 3, 9, 14)
    tied = (1, 5, 7, 11)
    expected = (first, first, first, late, late, (0, 3, 7, 9), high, tied,
                (7, 12, 1, 5), tied, (1, 4, 5, 7), (4, 8, 13, 1), high)
    capacities = (0, 1, 5, 15, 16)
    for capacity in capacities:
        ranked = _test(_switch, lambda v: v // 10, initial, 4, capacity, frames)
        assert ranked == expected
        full = _test(_switch, lambda v: v // 10, initial, None, capacity, frames)
        assert full[0] == full[1] == full[2] == (1, 2, 3, 1, 1, 2, 3, 0, 1, 1, 3, 2, 0, 1, 1, 3)
        assert full[3] == (3, 2, 3, 3, 1, 2, 3, 0, 1, 3, 3, 2, 0, 1, 3, 3)
    return len(items) * len(frames) * len(capacities) * 2


def _plain(x):
    return (x // 2) * 3 - 17


def _no_reads(x, read):
    return -x


def _branch(x, read):
    if x % 7 == 0:
        return x
    mode = read("mode")
    local = "f" + str(x % 6)
    v = read(local)
    if (mode + v) % 3 == 0:
        return read(local) + v
    other = "f" + str((x + mode + v) % 6)
    if read(other) < 0:
        return read(other) + read("base") - v
    return read(other) + x - mode


def _project(v):
    return -9 if -70 < v < 70 else v // 11


def _cases(rng, initial, k):
    names = tuple(initial or ())
    fields = dict(initial or {})
    pool = (-_BIG, _BIG, -36, -12, -2, -1, 0, 1, 2, 3, 4, 5, 9, 12, 13, 16, 18, 25, 199)
    data = []
    low = k or 0
    for step in range(32):
        phase = step % 16
        if phase == 0:
            items = tuple(rng.choices(pool, k=rng.randrange(19, 28)))
        elif phase == 7:
            items = tuple(rng.sample(items, len(items)))
        elif phase == 8:
            items = items[:low]
        elif phase == 9:
            items = (_BIG,) * max(low, 1)
        elif phase == 10:
            items = (1,) * max(low, 1)
        elif phase == 11:
            items = tuple(rng.choices(pool, k=rng.randrange(max(low, 1), 17)))
        elif phase == 14:
            items = tuple(reversed(items)) + (0, -1, -2)
        elif phase == 15:
            items = tuple(pool)
        else:
            items = tuple(list(items))

        changes = {}
        if names:
            if phase in (3, 12):
                changes = {f: rng.choice(pool) for f in names}
            elif phase in (2, 8):
                changes = fields.copy()
            elif phase not in (6, 10):
                for f in rng.sample(names, rng.randint(1, 2)):
                    changes[f] = rng.choice(pool)
            fields.update(changes)
        data.append((items, changes))
    return tuple(data)


def _hidden(rng):
    # The selected source and raw inputs move often inside a flat post interval.
    initial = {"select": 0, "a": 1, "b": 2, **{str(i): i for i in range(1, 8)}}
    items = (0, 2, 0, 1, 0, 3, 0, 4, 0, 2, 0, 5, 0, 6, 0, 7) * 3
    frames = [(items, {})]
    for i in range(1, 65):
        changes = {"select": i % 2, "a": i, "b": -i}
        changes[str(1 + i % 7)] = rng.randint(-60, 60)
        if i % 5 == 0:
            changes["a" if i % 2 == 0 else "b"] = 70
        if i % 9 == 0:
            changes.update({str(j): rng.choice((-_BIG, -70, 0, 70, _BIG)) for j in range(1, 8)})
        frames.append((items, changes))
    for k in (None, 1, 9, 17):
        _test(_switch, _project, initial, k, len(items), frames)
    return len(items) * len(frames) * 4


def main():
    rng = Random(2831)
    fields = {"mode": 1, "base": _BIG, **{f"f{i}": i - 3 for i in range(6)}}
    total = _hand() + _hidden(rng)
    for score, initial in ((_plain, None), (_no_reads, {}), (_branch, fields)):
        for k in (None, 1, 4, 12):
            for capacity in (0, 1, 6, 16, 32, _BIG):
                frames = _cases(rng, initial, k)
                _test(score, _project, initial, k, capacity, frames)
                total += sum(len(items) for items, _ in frames)
    assert total < 80_000


if __name__ == "__main__":
    main()
