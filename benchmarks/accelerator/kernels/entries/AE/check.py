"""Small differential tests for the online stream implementation."""

from random import Random

import kernel


def _storage(engine, cap):
    # Check the private bookkeeping independently of the result oracle.
    keys = engine.values.keys()
    assert len(keys) <= cap and len(engine.memo) <= cap
    assert engine.links.keys() <= keys
    for name, users in engine.users.items():
        assert users <= keys
        assert users == {key for key, names in engine.links.items() if name in names}
    if engine.frame is None:
        assert engine.active is engine.vector is engine.reply is engine.prefix is None
    else:
        assert cap and len(engine.frame) == len(engine.vector) <= cap
        assert set(engine.frame) == engine.active.keys() <= keys
        assert len(engine.reply) <= cap
        if engine.prefix is not None:
            assert engine.prefix == set(engine.frame[:engine.reply[-1] + 1])


def _compare(score, post, initial, k, cap, frames):
    original = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, cap)
    retained = []
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        answer = engine.apply(items, changes)
        assert type(answer) is tuple and all(type(i) is int for i in answer)
        assert answer == expected, (k, cap, items, changes, answer, expected)
        assert initial == original and (items, changes) == before
        assert engine.fields == fields
        _storage(engine, cap)
        retained.append((answer, expected))
    for answer, expected in retained:
        assert answer == expected
    return [answer for answer, _ in retained]


def _choose(x, read):
    if x < 0:
        return x
    name = "right" if read("gate") else "left"
    return x + read(name)


def _band(value):
    return 100 if value >= 10 else -2


def hand():
    items = (2, -4, 0, 2, 1)
    initial = {"gate": 0, "left": 1, "right": 3}
    frames = (
        (items, {}),
        (items, {"gate": 1}),              # Change reads but no final values.
        (items, {"left": 20}),
        (items, {"right": 8}),
        (items, {"right": 9}),
        (items, {"gate": 0, "left": 10}),
    )
    cold = (-2, -2, -2, -2, -2)
    full = [cold, cold, cold, (100, -2, -2, 100, -2),
            (100, -2, -2, 100, 100), (100, -2, 100, 100, 100)]
    ranked = [(0, 1, 2)] * 3 + [(0, 3, 1), (0, 3, 4), (0, 2, 3)]
    for cap in (0, 1, 4, 5, 32):
        assert _compare(_choose, _band, initial, None, cap, frames) == full
        assert _compare(_choose, _band, initial, 3, cap, frames) == ranked

    # The stream owns its fields even if the caller reuses the dictionary.
    external = dict(initial)
    stream = kernel.make(_choose, _band, external, None, 12)
    external["left"] = 200
    assert stream.apply(items, {}) == cold

    # Equal post values on either side of a hole imply nothing about the hole.
    singleton = lambda x: 777 if x == 41 else -1
    divergent = (((40, 42), {}), ((41, 41, 40), {}), ((), {}))
    assert _compare(int, singleton, None, None, 8, divergent) == [
        (-1, -1), (777, 777, -1), ()]

    # Both outsiders change below an existing tie, then move into that tie.
    state = {"a": 2, "b": 8, "c": 11, "d": -1}
    lookup = lambda x, read: read("abcd"[x])
    keys = (0, 3, 1, 2, 3, 0)
    revised = ((keys, {}), (keys, {"a": 7, "d": 3}), (keys, {"a": 8}),
               (keys, {"d": 8}), (keys[::-1], {}))
    out = _compare(lookup, lambda x: x // 4, state, 2, 6, revised)
    assert out == [(2, 3), (2, 3), (0, 2), (0, 1), (0, 1)]

    # Later ties cannot displace earlier copies. A subsequent loss exposes
    # the latest values of those ties, including duplicated winners.
    state = {"a": 5, "b": 5, "c": 3, "d": 0}
    keys = (0, 1, 2, 3, 2, 3, 0)
    changes = ({}, {"c": 5}, {"d": 5}, {"b": 3}, {"c": 3}, {"d": 2}, {"b": 5})
    out = _compare(lookup, int, state, 2, 7, ((keys, change) for change in changes))
    assert out == [(0, 1), (0, 1), (0, 1), (0, 2), (0, 3), (0, 6), (0, 1)]

    # Long cold groups, strong repetition, and a hot prefix hiding a cold tail.
    source = tuple(range(257))
    for score in (int, lambda x: x % 3, lambda x: max(0, x - 14)):
        for cap in (0, 1, 64, 300):
            _compare(score, _band, None, 7, cap,
                     ((source, {}), (source[::-1], {}), (source[17:] * 2, {})))
    probe = kernel.make(int, _band, None, None, 300)
    assert probe.apply(source, {}) == tuple(map(_band, source))
    assert len(probe.memo) == 8


def _watched(x, read):
    if x % 7 == 0:
        return -x
    if (read("switch") + x) % 2:
        base = read("lower")
        if base < x:
            base += read("lower")
    else:
        base = read("upper")
    if (base + x) % 3 == 0:
        base -= read("bias")
    return (x + base) // (1 + read("scale") % 7)


def _plain(x):
    return x if x % 7 == 0 else (x % 47) // 3 - 6


def _post(x):
    return x // 9 if x > 100 or x < -100 else (x // 5) % 4


def _frames(seed, k, initial):
    rng = Random(seed)
    big = 1 << 160
    pool = (-big, big, big + 1, -big - 1) + tuple(range(-11, 18))
    state = dict(initial or {})
    names = tuple(state)
    items = ()
    for turn in range(24):
        if turn % 8 == 0:
            n = rng.randrange(k or 0, 25)
            items = tuple(rng.choice(pool) for _ in range(n))
        elif turn % 8 == 3:
            items = items[::-1]
        elif turn % 8 == 4:
            items = (rng.choice(pool),) * (k or 1)
        elif turn % 8 == 6:
            items = () if k is None else tuple(rng.choice(pool) for _ in range(k))
        elif turn % 8 == 7:
            items = tuple(rng.choice(pool) for _ in range(19))
        changes = {}
        if names:
            if turn % 6 == 0:
                changes = {name: rng.choice(pool) for name in names}
            elif turn % 6 == 1:
                changes = {"switch": state["switch"] + 1}
            elif turn % 6 == 2:
                changes = state.copy()
            elif turn % 6 in (3, 4):
                changes = {rng.choice(names): rng.choice(pool)}
        state.update(changes)
        yield items, changes


def main():
    hand()
    fields = {"switch": 0, "upper": 5, "lower": -8, "bias": 2, "scale": 1}
    total = 0
    for seed in (1, 2):
        for score, initial in ((_plain, None), (_watched, fields),
                               (lambda x, read: _plain(x), {})):
            for k in (None, 1, 4, 9):
                frames = tuple(_frames(seed, k, initial))
                for cap in (0, 1, 5, 12, 32, 1 << 100):
                    total += sum(len(items) for items, _ in frames)
                    _compare(score, _post, initial, k, cap, frames)
    assert total + 13000 < 80000


if __name__ == "__main__":
    main()
