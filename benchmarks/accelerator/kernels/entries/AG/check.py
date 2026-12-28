"""Direct differential checks for the bounded composition kernel."""

from random import Random

import kernel


def _bounds(stream, cap):
    keys = stream._final.keys()
    assert len(keys) <= cap and len(stream._posts) <= cap
    assert stream._dirty <= keys
    for listeners in stream._listeners.values():
        assert listeners <= keys
    if stream._items is not None:
        assert cap and len(stream._items) <= cap
        assert set(stream._items) == stream._keys <= keys
        assert stream._keys.isdisjoint(stream._dirty)
        assert len(stream._answer) <= cap
        if stream._witness is not None:
            assert len(stream._witness) <= cap
    else:
        assert stream._keys is stream._answer is stream._witness is stream._floor is None


def _check(score, post, initial, k, cap, frames, hand=None):
    state = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, cap)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # Private copy has to survive changes in the caller.
    saved = []
    total = 0
    for index, (items, changes) in enumerate(frames):
        original = changes.copy()
        old_order = tuple(list(items))
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        expected = values if k is None else tuple(sorted(
            range(len(items)), key=lambda i: (-values[i], i))[:k])
        if hand is not None:
            assert expected == hand[index]
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (index, k, cap, answer, expected)
        assert changes == original and items == old_order
        if supplied is not None:
            assert not supplied
        saved.append((answer, expected))
        _bounds(stream, cap)
        total += len(items)
    assert all(answer == expected for answer, expected in saved)
    return total


def _branch(x, read):
    if x == 0:
        return read("right" if read("route") else "left")
    if x == 1:
        return read("extra")
    return 20 if x < 0 else x


def _band(raw):
    return min(2, max(0, raw // 8))


def _hand():
    initial = {"route": 0, "left": 1, "right": 7, "extra": 8}
    a = (0, 1, 0, -1, 1, 2)
    b = (8, 1, 8, -1, 1, 2)
    frames = (
        (a, {}),
        (a, {"route": 1}),        # A hidden change of dependency.
        (a, {"right": 8}),        # Enters a tie at its earliest position.
        (a, {"extra": 16}),
        (a, {"right": 0}),        # Both old and new are below the cutoff.
        (b, {}),                   # Recreates an earlier vector with new keys.
        (b, {"right": 16}),       # A dormant key becomes dirty.
        (a, {"right": 16}),
        (a, {"route": 0, "left": 8, "extra": 0}),
    )
    full = ((0, 1, 0, 2, 1, 0), (0, 1, 0, 2, 1, 0),
            (1, 1, 1, 2, 1, 0), (1, 2, 1, 2, 2, 0),
            (0, 2, 0, 2, 2, 0), (1, 2, 1, 2, 2, 0),
            (1, 2, 1, 2, 2, 0), (2, 2, 2, 2, 2, 0),
            (1, 0, 1, 2, 0, 0))
    rank = ((3, 1), (3, 1), (3, 0), (1, 3), (1, 3),
            (1, 3), (1, 3), (0, 1), (3, 0))
    total = 0
    for cap in (0, 1, 4, 6, 30):
        total += _check(_branch, _band, initial, None, cap, frames, full)
        total += _check(_branch, _band, initial, 2, cap, frames, rank)
    return total


def _plain(x):
    return x * 3 - 11 if x & 1 else -x


def _unused(x, read):
    return x - 4


def _watched(x, read):
    if x % 5 == 0:
        return x
    side = "a" if (read("route") ^ x) & 1 else "b"
    level = x + read(side)
    if level < read("gate"):
        return level + read("low") - read("gate")
    if level == read("gate"):
        return read("equal")
    return level - read(side) // 2 + read("high")


def _project(raw):
    return raw // 3 - 1


def _frames(rng, initial, k):
    huge = (1 << 2048) + 17
    pool = (-huge, -29, -8, -2, -1, 0, 0, 1, 1, 2, 3, 5, 7, 14, 20, 44, huge)
    names = tuple(initial or ())
    state = dict(initial or {})
    old = ()
    for step in range(28):
        changes = {}
        if names:
            phase = step % 7
            if phase == 1:
                name = rng.choice(names)
                changes[name] = state[name]
            elif phase == 2:
                changes["route"] = state["route"] ^ 1
            elif phase == 3:
                changes = {name: rng.choice(pool) for name in names}
            elif phase >= 4:
                for name in rng.sample(names, rng.randint(1, 3)):
                    changes[name] = rng.randint(-10, 24)
            state.update(changes)

        if step % 14 == 0:
            items = (rng.choice(pool),) * 20
        elif k is None and step % 14 == 7:
            items = ()
        elif step % 7 in (1, 2, 4):
            items = tuple(list(old))
        elif step % 7 == 5:
            items = old[::-1]
        else:
            n = rng.randint(k or 0, 20)
            items = tuple(rng.choice(pool) for _ in range(n))
        yield items, changes
        old = items


def main():
    total = _hand()
    initial = {"route": 0, "a": 2, "b": -4, "gate": 3, "low": 7, "equal": 0, "high": -2}
    for seed, post in ((1, _band), (2, _project)):
        rng = Random(seed)
        for score, fields in ((_plain, None), (_unused, {}), (_watched, initial)):
            for k in (None, 1, 3, 8):
                frames = tuple(_frames(rng, fields, k))
                for cap in (0, 1, 4, 13, 34, 1 << 100):
                    total += _check(score, post, fields, k, cap, frames)
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
