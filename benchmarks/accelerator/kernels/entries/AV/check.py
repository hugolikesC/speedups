"""Deterministic direct comparisons and internal cutoff invariants."""

from random import Random

import kernel


HUGE = 1 << 210
LOCAL = tuple("offset_%d" % i for i in range(8))
NAMES = tuple("slot_%d" % i for i in range(96))


def _reference(score, post, fields, k, items):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        read = fields.__getitem__
        values = tuple(post(score(x, read)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _invariants(engine, capacity):
    assert len(engine.memo) <= capacity and len(engine.posts) <= capacity
    if engine.fields is not None:
        assert engine.deps.keys() == engine.memo.keys()
        for name, users in engine.users.items():
            assert users and all(name in engine.deps[key] for key in users)
        for key, names in engine.deps.items():
            assert all(key in engine.users[name] for name in names)
    if engine.items is None:
        assert engine.where is None and engine.values is None and engine.reply is None
        assert engine.front is None and engine.fence is None
        return
    assert len(engine.items) <= capacity
    values = [engine.memo[x] for x in engine.items]
    if engine.k is None or engine.values is not None:
        assert engine.values == values
    if engine.where is not None:
        assert set(engine.where) == set(engine.items)
        cap = len(engine.items) if engine.k is None else engine.limit + 1
        for key, positions in engine.where.items():
            assert positions == [i for i, x in enumerate(engine.items) if key == x][:cap]
    if engine.k is not None:
        all_ranks = sorted((-v, i) for i, v in enumerate(values))
        assert engine.front == [pair for pair in all_ranks if pair <= engine.fence]
        assert engine.k <= len(engine.front) <= engine.size <= len(engine.items)


def _exercise(score, post, initial, k, capacity, stream):
    original = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, capacity)
    saved = []
    for items, changes in stream:
        frozen = (tuple(list(items)), changes.copy())
        if state is not None:
            state.update(changes)
        expected = _reference(score, post, state, k, items)
        actual = engine.apply(items, changes)
        assert (items, changes) == frozen and initial == original
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (k, capacity, items, changes, expected, actual)
        _invariants(engine, capacity)
        saved.append((actual, expected, items, changes, frozen))
    for actual, expected, items, changes, frozen in saved:
        assert actual == expected and (items, changes) == frozen
    return tuple(entry[0] for entry in saved)


def _switch(x, read):
    if x != 0:
        return x
    return read("right" if read("switch") else "left")


def _identity(x):
    return x


def _hand():
    items = (0, 0, 1, 2, 3, 4, 5, 6)
    initial = {"switch": 0, "left": 4, "right": 5}
    frames = tuple((items, change) for change in (
        {}, {"switch": 1}, {"left": HUGE}, {"right": -6}, {"switch": 0}))
    out = _exercise(_switch, lambda x: x // 2, initial, 3, 8, frames)
    assert out == ((7, 0, 1), (7, 0, 1), (7, 0, 1), (7, 5, 6), (0, 1, 7))
    # Changing the caller's dictionary after construction must be invisible.
    engine = kernel.make(_switch, _identity, initial, None, 1)
    initial["left"] = 17
    assert engine.apply((), {"right": -99}) == ()
    assert engine.apply((0, 0), {}) == (4, 4)
    assert engine.apply((0,), {"switch": 1}) == (-99,)
    plain = (8, 9, 8, 12, -3, 7, 12)
    assert _exercise(_identity, lambda x: x // 2, None, 4, 0, ((plain, {}),)) == (
        (3, 6, 0, 1),)


def _field(x, read):
    return read(NAMES[x])


def _cutoffs():
    keys = tuple(range(96))
    initial = {name: -i for i, name in enumerate(NAMES)}
    stream = [(keys, edits) for edits in (
        {}, {NAMES[0]: -200}, {NAMES[20]: -7},
        {NAMES[i]: -200 for i in range(1, 5)},
        {NAMES[i]: HUGE for i in range(9, 18)},
        {NAMES[i]: 0 for i in keys}, {NAMES[1]: -HUGE},
        {NAMES[7]: -HUGE, NAMES[8]: -HUGE})]
    swapped = (4, 1, 2, 3, 0) + keys[5:]
    stream.extend(((swapped, {}), (swapped, {NAMES[4]: 15}), (keys[::-1], {})))
    for k in (1, 4, 13, 95, 96):
        _exercise(_field, _identity, initial, k, 96, stream)

    # Only the first copy of key zero can enter the reserve at score 2.
    repeated = (1, 0) + tuple(range(2, 10)) + (0,) * 86
    initial = {name: 10 - i for i, name in enumerate(NAMES)}
    initial[NAMES[0]] = -10
    frames = tuple((repeated, edits) for edits in (
        {}, {NAMES[0]: 2}, {NAMES[i]: -20 for i in range(1, 5)},
        {NAMES[0]: -10}, {NAMES[0]: 100}, {NAMES[0]: -10}, {}))
    _exercise(_field, _identity, initial, 4, 96, frames)
    mixed = (0, 0, 2, 2, 5, 1, 0, 3) * 12
    _exercise(_field, _identity, initial, 3, 6, (
        (mixed, {}), (mixed, {NAMES[0]: 9}), (keys[:6], {}),
        (keys[1:7], {NAMES[0]: -1}), (keys[1:7], {NAMES[6]: 10})))

    # Same length, different keys and positions, changing raw values,
    # and one projected value unchanged despite a replacement.
    page = list(range(80))
    frames = [(tuple(page), {})]
    for pos, value in ((2, 2000), (79, -1), (0, 2001), (2, 2001),
                       (0, -HUGE), (77, -HUGE), (76, -HUGE), (2, -HUGE)):
        page[pos] = value
        frames.append((tuple(page), {}))
    _exercise(_identity, lambda x: x // 3, None, 3, 80, frames)


def _watched(x, read):
    if x % 7 == 0:
        return x
    mode = read("mode")
    name = LOCAL[(x + mode) % len(LOCAL)]
    y = read(name)
    if y < 0:
        return y - read("bias") + read(name)
    if read("mode") % 2:
        return (x + y) // 3
    return x - read(LOCAL[(x + 1) % len(LOCAL)])


def _plain(x):
    return x // 5 - 2 * (x % 6)


def _empty(x, read):
    return _plain(x)


def _post(x):
    return x % 9 - 4 if x % 3 else -(x // 3)


def _generate(rng, initial, k):
    fields = dict(initial or {})
    minimum = k or 0
    frame = ()
    parts = []
    for j, length in enumerate((minimum, minimum, 6, 6, 6, 23, 23, 23,
                                23, 23, 42, 42, 42, 42, 42, 9, 9, minimum)):
        size = max(minimum, length)
        if size != len(frame):
            values = (-HUGE, HUGE, -11, 0, 0, 1, 2, 3, 4, 5, 10)
            frame = tuple(rng.choice(values) if rng.randrange(3) else rng.randint(-50, 50)
                          for _ in range(size))
        elif j % 5 == 2:
            frame = frame[::-1]
        elif j % 5 == 4 and size:
            index = rng.randrange(size)
            frame = frame[:index] + (rng.randint(-50, 50),) + frame[index + 1:]
        edits = {}
        if fields:
            key = rng.choice(tuple(fields))
            if j % 7 == 1:
                edits[key] = fields[key]
            elif j % 7 in (2, 4, 5):
                edits[key] = rng.choice((-HUGE, -1, 0, 1, HUGE))
            elif j % 7 == 3:
                edits["mode"] = fields["mode"] + 1
            elif j % 7 == 6:
                edits = {name: rng.randint(-12, 12) for name in fields}
            fields.update(edits)
        parts.append((frame, edits))
    return tuple(parts)


def main():
    _hand()
    _cutoffs()
    watched = {name: i - 3 for i, name in enumerate(LOCAL)}
    watched.update(mode=0, bias=-HUGE)
    total = 0
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in ((None, _plain), ({}, _empty), (watched, _watched)):
            for k in (None, 1, 5, 16):
                for capacity in (0, 1, 7, 28, 96):
                    stream = _generate(rng, initial, k)
                    total += sum(len(frame) for frame, _ in stream)
                    _exercise(score, _post, initial, k, capacity, stream)
    assert total + 8000 < 80000


if __name__ == "__main__":
    main()
