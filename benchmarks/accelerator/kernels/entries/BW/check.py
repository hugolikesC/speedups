"""Small differential checks of exact streaming projection and ranking."""

from random import Random

from kernel import make


_BIG = (1 << 147) + 13


def _run(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    engine = make(score, post, initial, k, capacity)
    assert initial == fields
    # A caller can reuse the original dictionary after construction.
    if initial:
        initial[next(iter(initial))] += 1000
    saved = []
    count = 0
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if fields is None:
            values = [post(score(x)) for x in items]
        else:
            fields.update(changes)
            values = [post(score(x, fields.__getitem__)) for x in items]
        if k is None:
            expected = tuple(values)
        else:
            expected = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        reply = engine.apply(items, changes)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected, (k, capacity, len(saved), reply, expected)
        assert (items, changes) == before
        saved.append((reply, expected))
        count += len(items)

        # Verify retention bounds after the temporary frame has gone away.
        assert len(engine._values) <= capacity and len(engine._posts) <= capacity
        assert engine._items is None or len(engine._items) <= capacity
        if engine._items is not None:
            assert set(engine._items) <= engine._values.keys()
        if fields is not None:
            assert engine._values.keys() == engine._deps.keys()
            for name, users in engine._users.items():
                assert users <= engine._values.keys()
                assert all(name in engine._deps[x] for x in users)
            for x, names in engine._deps.items():
                assert all(x in engine._users[name] for name in names)
    assert all(reply == expected for reply, expected in saved)
    return count, tuple(reply for reply, _ in saved)


def _hand():
    def choose(x, read):
        if x % 2:
            return x
        return read("b" if read("switch") else "a")

    items = (4, 1, 4, 9, 7, 0)
    frames = (
        (items, {}), (items, {"switch": 1}), (items, {"b": -6}),
        (items, {"a": 80}), (items, {"switch": 0, "a": 4}),
    )
    count, got = _run(choose, lambda s: s // 2, {"switch": 0, "a": 6, "b": 7},
                      3, 8, frames)
    assert got == ((3, 0, 2), (3, 0, 2), (3, 4, 1), (3, 4, 1), (3, 4, 0))
    return count


def _watch(x, read):
    if x % 7 == 0:
        return -x
    lane = (x + read("route")) % 3
    unit = read(("red", "blue", "green")[lane])
    if unit < 0:
        return read("offset") - unit + x % 4
    return (unit + read("route") + x) // 3


def _random(seed, watched, k):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    names = ("route", "red", "blue", "green", "offset")
    fields = dict(zip(names, (0, -3, 5, 6, _BIG)))
    options = (-_BIG, _BIG, -7, -2, -1, 0, 1, 2, 4, 13)
    frames = []
    items = ()
    for j in range(21):
        if j % 7 == 0:
            length = (k or 0) + pick(42)
            items = tuple(options[pick(len(options))] for _ in range(length))
        elif j % 7 == 3:
            items = items[::-1]
        elif j % 7 == 5:
            items = tuple(pick(101) - 50 for _ in range(45))
        if k is None and j == 12:
            items = ()
        changes = {}
        if watched:
            if j % 5 == 1:
                changes = {name: options[pick(len(options))] for name in names}
            elif j % 5 == 2:
                changes = {"route": fields["route"]}
            elif j % 5:
                changes[names[pick(5)]] = options[pick(len(options))]
            fields.update(changes)
        frames.append((items, changes))
    return frames


def _spikes():
    # Many equal answers and a handful of large positive and negative outliers.
    items = tuple(range(96)) + (10, 11, 12, 10)
    dense = {str(i): i * 8 for i in range(36)}
    crowded = (42,) * 30 + items[30:]
    return (
        (items, {}), (items, {"10": _BIG, "11": _BIG, "12": -_BIG}),
        (items, {"10": -_BIG, "11": 0}), (items, {"12": 0}),
        (items, dense), (items, dict.fromkeys(dense, 0)),
        (items[::-1], {"1": _BIG}), (crowded, {"1": 0}),
        (crowded, {"42": -100}), (crowded, {"42": 100}),
        (crowded, {"42": 0}),
    )


def main():
    total = _hand()
    for seed in (1, 2):
        for watched in (False, True):
            for k in (None, 1, 9):
                frames = _random(seed, watched, k)
                for capacity in (0, 1, 13, 96):
                    initial = ({"route": 0, "red": -3, "blue": 5, "green": 6,
                                "offset": _BIG} if watched else None)
                    fn = _watch if watched else lambda x: x % 17 - 8
                    total += _run(fn, lambda y: y // 4, initial, k, capacity, frames)[0]

    for k in (None, 4, 78, 99, 100):
        for capacity in (1, 100):
            total += _run(lambda x, read: read(str(x)), lambda y: y // 4,
                          {str(i): 0 for i in range(96)}, k, capacity, _spikes())[0]

    # No fields, and an empty frame between two appearances of an old key.
    total += _run(lambda x, read: x, lambda y: -y, {}, None, 1,
                  (((_BIG,), {}), ((), {}), ((-_BIG,), {}), ((_BIG,), {})))[0]
    blocks = tuple((tuple(range(begin, begin + 128)), {}) for begin in (0, 128, -128, 0))
    for score in (lambda x: x * _BIG, lambda x: x % 3, lambda x: x % 128):
        for cap in (0, 1, 64, 512):
            total += _run(score, lambda y: 7 - y // 2, None, 90, cap, blocks)[0]

    # Every eighth input is sampled in these frames. The sample can be
    # misleading in either direction without affecting a single answer.
    for fn in (lambda x: 0 if x % 8 == 0 else x, lambda x: x if x % 8 == 0 else 0):
        total += _run(fn, lambda y: y + _BIG, None, 108, 7, blocks)[0]

    # Check admission directly without using side effects in either callback.
    injective = make(lambda x: x, lambda y: -y, None, None, 256)
    equal = make(lambda x: 11, lambda y: -y, None, None, 256)
    keys = tuple(range(128))
    assert injective.apply(keys, {}) == tuple(-x for x in keys)
    assert len(injective._posts) == 16
    assert equal.apply(keys, {}) == (-11,) * 128 and equal._posts == {11: -11}
    total += 256
    rare = make(lambda x: _BIG if x == 0 else 7, lambda y: -y, None, 100, 1)
    assert rare.apply(keys, {}) == tuple(range(1, 101)) and rare._posts == {7: -7}
    total += 128
    assert total < 80_000


if __name__ == "__main__":
    main()
