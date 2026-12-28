"""Direct reference comparisons and bounded-state checks."""

from random import Random

import kernel


_HUGE = 1 << 213


def _plain(x):
    return x * 3 - 2 if x % 4 else x % 11


def _watched(x, read):
    if x % 7 == 0:
        return x
    if x % 7 == 1:
        return read("a") + read("a") + x
    side = "a" if (read("gate") + x) % 2 else "b"
    weight = read(side)
    if (weight + x) % 3 == 1:
        return weight + read("offset") - x
    return weight * x - read(side)


def _project(x):
    return -(x // 5) if x % 3 else x % 7


def _identity(x):
    return x


def _state(engine, capacity):
    assert len(engine) <= capacity and len(engine._projected) <= capacity
    assert engine._active is None
    assert engine._src.cold is None or engine._src.cold <= engine.keys()
    assert engine._raw.cold is None or engine._raw.cold <= engine._projected.keys()
    for group in engine._readers.values():
        assert group <= engine.keys()
    total = 0
    for saved in (engine._recent, engine._other):
        if saved is not None:
            keys, reply = saved
            assert set(keys) <= engine.keys() and len(reply) <= len(keys)
            total += len(keys)
    assert total <= capacity
    if not capacity:
        assert engine._floor is None and not engine._readers


def _compare(score, post, start, k, cap, frames):
    initial = None if start is None else start.copy()
    fields = None if start is None else start.copy()
    engine = kernel.make(score, post, initial, k, cap)
    assert initial == start
    saved = []
    volume = 0
    for items, changes in frames:
        old_input = (list(items), changes.copy())
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(items)), key=lambda j: (-values[j], j))
            expected = tuple(order[:k])
        result = engine.apply(items, changes)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == expected, (k, cap, items, changes, result, expected)
        assert old_input == (list(items), changes) and initial == start
        saved.append((result, expected, items, changes, old_input))
        volume += len(items)
        _state(engine, cap)
        assert engine._fields == fields
    for result, expected, items, changes, old_input in saved:
        assert result == expected and old_input == (list(items), changes)
    return volume


def _hand():
    def side(x, read):
        if not x:
            return 0
        name = "b" if read("gate") else "a"
        return x + read(name) + read(name)

    def half(x):
        return x // 2

    items = (4, 1, 4, 0, -5)
    other = (0, -5, 4, 1, 4)
    start = {"gate": 0, "a": 2, "b": -3}
    full = kernel.make(side, half, start, None, 10)
    rank = kernel.make(side, half, start, 3, 4)
    start["a"] = 99
    old = full.apply(items, {})
    first = rank.apply(items, {})
    assert old == (4, 2, 4, 0, -1) and first == (0, 2, 1)
    assert full.apply((), {"gate": 1}) == ()
    assert full.apply(items, {"a": 50}) == (-1, -3, -1, 0, -6)
    assert rank.apply(items, {"gate": 1, "a": 50}) == (3, 0, 2)
    assert full.apply(other, {"b": 1}) == (0, -2, 3, 1, 3)
    assert rank.apply(other, {"b": 1}) == (2, 4, 3)
    assert old == (4, 2, 4, 0, -1) and first == (0, 2, 1)
    assert start == {"gate": 0, "a": 99, "b": -3}
    return 30


def _mixed(rng):
    volume = 0
    for initial in (None, {}, {"a": 2, "b": -7, "gate": 0, "offset": _HUGE}):
        if initial is None:
            score = _plain
        elif not initial:
            score = lambda x, read: _plain(x)
        else:
            score = _watched
        for k in (None, 1, 5):
            for cap in (0, 1, 4, 13, 31, 1 << 95):
                frames = []
                current = dict(initial or {})
                previous = ()
                for t in range(32):
                    n = max(k or 0, (0, 1, 7, 19, 21, 42, 5, 16)[t % 8])
                    if t % 8 == 5:
                        items = previous
                    elif t % 8 == 6:
                        items = previous[::-1]
                    else:
                        items = tuple(rng.choice((rng.randrange(-17, 18), _HUGE, -_HUGE,
                                                  rng.randrange(-7, 8), t)) for _ in range(n))
                    previous = items
                    changes = {}
                    if current:
                        if t % 6 == 0:
                            changes = {f: rng.randrange(-9, 10) for f in current}
                        elif t % 6 == 1:
                            changes = {"gate": current["gate"] + 1}
                        elif t % 6 == 2:
                            changes = current.copy()
                        elif t % 6 == 3:
                            changes = {"b": rng.choice((_HUGE, -_HUGE, t))}
                        current.update(changes)
                    frames.append((items, changes))
                volume += _compare(score, _project, initial, k, cap, frames)
    return volume


def _scan(frames, cap, size, cycles):
    # Count distinct keys absent at entry without instrumenting either callback.
    engine = kernel.make(_identity, _identity, None, None, cap)
    source = raw = volume = 0
    for items in frames:
        missing = set(items).difference(engine)
        source += len(missing)
        raw += len(missing.difference(engine._projected))
        assert engine.apply(items, {}) == items
        _state(engine, cap)
        volume += len(items)
    assert source == size + (cycles - 1) * max(0, size - cap)
    assert raw == size
    return volume


def _periods():
    volume = 0
    for cap in (1, 31, 64):
        for size in (max(1, cap - 1), cap, cap + 1):
            cycle = tuple(range(size))
            for step in (1, (size + 1) // 2, size):
                blocks = [cycle[i:i + step] for i in range(0, size, step)]
                volume += _scan(blocks * 8, cap, size, 8)
    # Replacement phases leave obsolete residents that must age out.
    engine = kernel.make(_identity, _identity, None, None, 17)
    for start in (0, 100, 200):
        keys = tuple(range(start, start + 17))
        for _ in range(7):
            assert engine.apply(keys, {}) == keys
            _state(engine, 17)
            volume += len(keys)
        assert set(engine) == set(keys)
    return volume


def _long_ranks(rng):
    volume = 0
    base = tuple(rng.randrange(-90, 91) for _ in range(181))
    frames = []
    for i in range(16):
        items = base[i:] + base[:i]
        if i % 5 == 2:
            items = (0,) * 159
        elif i % 5 == 3:
            items = tuple(-_HUGE - x for x in items)
        frames.append((items, {}))
    for cap in (0, 107, 182):
        volume += _compare(_identity, _identity, None, 7, cap, frames)
    active = {"a": 2, "b": -3, "gate": 0, "offset": 1}
    shifting = [(items, {"gate": i // 3, "offset": -i})
                for i, (items, _) in enumerate(frames)]
    for cap in (1, 101):
        volume += _compare(_watched, _project, active, 8, cap, shifting)
    return volume


def main():
    rng = Random(2)
    total = _hand() + _mixed(rng) + _periods() + _long_ranks(rng)
    assert total < 80000


if __name__ == "__main__":
    main()
