"""Small deterministic comparisons with direct callback evaluation."""

from random import Random

import kernel


_BIG = 1 << 141
_FIELDS = ("a", "b", "c", "d", "e", "f")
_INITIAL = dict(zip(("mode",) + _FIELDS, (0, -7, 8, -2, 17, 1, -4)))


def _plain(x):
    if abs(x) > 100:
        return 3 * x - 1
    return (x * x + 3 * x) % 43 - 21


def _watched(x, read):
    if x % 7 == 0:
        return x
    mode = read("mode")
    name = _FIELDS[(x + mode) % 6]
    v = read(name)
    if x % 2:
        v += read(name) + read(_FIELDS[(x - v) % 6])
    if (v + mode) % 5 == 0:
        v -= sum(read(field) for field in _FIELDS)
    return v - x


def _post(v):
    return v // 5 if v % 4 else -(v // 9)


def _identity(v):
    return v


def _bounds(stream, capacity, values):
    # Also verify the implementation's private invariants between frames.
    table = stream.source
    assert len(table) <= capacity and len(table.post) <= capacity
    if stream.items is not None:
        assert len(stream.items) <= capacity and all(x in table for x in stream.items)
        assert len(stream.reply) <= capacity
    assert table.paths.keys() <= table.keys()
    for x, path in table.paths.items():
        assert all(name in table.users and x in table.users[name] for name in path)
    for name, keys in table.users.items():
        assert keys and all(name in table.paths[x] for x in keys)
    f = stream.front
    if f is not None and f.old:
        assert f.old == values[:capacity]
        assert f.k <= len(f.leaders) <= min(len(f.old), f.width)
        whole = sorted((v, -i) for i, v in enumerate(f.old))
        assert f.leaders == whole[-len(f.leaders):]


def _run(score, post, initial, k, capacity, frames):
    state = None if initial is None else initial.copy()
    initial_copy = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    history = []
    count = 0
    for items, changes in frames:
        original = (tuple(list(items)), changes.copy())
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        expected = values if k is None else tuple(
            sorted(range(len(items)), key=lambda i: (-values[i], i))[:k]
        )
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (k, capacity, result, expected)
        assert initial == initial_copy and (items, changes) == original
        _bounds(stream, capacity, values)
        history.append((result, expected, items, changes, original))
        count += len(items)
    for actual, expected, items, changes, original in history:
        assert actual == expected and (items, changes) == original
    return count


def _hand():
    def score(x, read):
        if x == 0:
            return 10
        if x < 0:
            return read("b") + x
        return read("b" if read("choice") else "a") + 2 * x

    items = (1, 0, 2, 1, -1)
    state = {"choice": 0, "a": 10, "b": 8}
    ordered = kernel.make(score, lambda x: x // 4, state, None, 5)
    ranked = kernel.make(score, lambda x: x // 4, state, 2, 4)
    state.clear()  # Both streams must already have their own copy.
    rows = (
        ({}, (3, 2, 3, 3, 1), (0, 2)),
        ({"b": 15, "choice": 1}, (4, 2, 4, 4, 3), (0, 2)),
        ({"a": 99}, (4, 2, 4, 4, 3), (0, 2)),
        ({"b": 0}, (0, 2, 1, 0, -1), (1, 2)),
        ({"choice": 0}, (25, 2, 25, 25, -1), (0, 2)),
    )
    for edits, values, picks in rows:
        assert ordered.apply(items, edits) == values
        assert ranked.apply(items, edits) == picks
    return len(items) * len(rows) * 2


def _random_frames(rng, initial, minimum):
    state = {} if initial is None else initial.copy()
    pool = tuple(range(-9, 13)) + (_BIG, -_BIG, 0, 0, 1)
    items = (0,) * minimum
    for i in range(23):
        if i % 6 == 0:
            items = (0,) * minimum
        elif i % 6 == 1:
            items = tuple(rng.choices(pool, k=rng.randint(minimum, 35)))
        elif i % 6 == 2:
            items = items[::-1]
        elif i % 6 == 4:
            items += (rng.choice(pool),)
        elif i % 6 == 5:
            items = tuple(rng.choices(pool, k=rng.randint(minimum, 35)))
        edits = {}
        if state:
            if i % 5 == 1:
                edits = {name: rng.choice(pool) for name in state}
            elif i % 5 == 2:
                edits = {"a": state["a"]}
            elif i % 5 == 3:
                edits = {"mode": state["mode"] + 1}
            elif i % 5 == 4:
                edits = {rng.choice(_FIELDS): rng.choice(pool)}
            state.update(edits)
        yield items, edits


def _scans():
    forward = tuple(range(32))
    reverse = forward[::-1]
    for i in range(12):
        order = forward if i < 6 or i % 2 else reverse
        for j in range(0, 32, 4):
            yield order[j:j + 4], {}
    for i in range(12):
        yield forward[::2], {}
        yield forward[1::2], {}
        yield forward if i % 2 else reverse, {}


def _boundary():
    count = 0
    for width in (11, 13):
        stream = kernel.make(_watched, _post, _INITIAL, 3, 12)
        forward = tuple(range(width))
        reverse = forward[::-1]
        for turn in range(24):
            items = forward if turn < 12 or turn % 2 else reverse
            if turn:
                missing = set(items) - stream.source.keys()
                assert len(missing) == max(0, width - 12)
            values = tuple(_post(_watched(x, _INITIAL.__getitem__)) for x in items)
            expected = tuple(sorted(range(width), key=lambda i: (-values[i], i))[:3])
            assert stream.apply(items, {}) == expected
            _bounds(stream, 12, values)
            count += width
    return count


def _rank_edges():
    items = list(range(256, 0, -1))
    yield tuple(items), {}
    for i in range(9):
        items[i] = -_BIG
        yield tuple(items), {}
    items[9:15] = [_BIG] * 6
    yield tuple(items), {}
    yield tuple(items[:-1]), {}
    yield tuple(items) + (_BIG, _BIG + 1), {}
    tied = [5] * 256
    yield tuple(tied), {}
    for i in (11, 10, 1, 0, 201):
        tied[i] = 4
        yield tuple(tied), {}
        tied[i] = 5
        yield tuple(tied), {}
    yield tuple(tied) + (5,) * 128, {}
    yield tuple(tied) + (6, 7, 6, 5) * 32, {}
    yield tuple(reversed(items)), {}


def main():
    count = _hand() + _boundary()
    rng = Random(1)
    for initial, score in ((None, _plain), ({}, lambda x, read: _plain(x)),
                           (_INITIAL, _watched)):
        for k in (None, 1, 5, 11):
            frames = tuple(_random_frames(rng, initial, k or 0))
            for capacity in (0, 1, 7, 17, 34, _BIG):
                count += _run(score, _post, initial, k, capacity, frames)
    for cap in (31, 33):
        count += _run(_identity, _identity, None, 3, cap, _scans())
        count += _run(_watched, _post, _INITIAL, None, cap, _scans())
    for k in (3, 6):
        count += _run(_identity, _identity, None, k, 256, _rank_edges())
    count += _run(_plain, _post, None, 1, 0, [((7,), {}), ((-7,), {})])
    count += _run(_watched, _post, _INITIAL, None, 2,
                  [((1,), {}), ((), {"mode": -2}), ((1,), {}), ((), {})])
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
