"""Small direct comparisons and focused checks of the reversible groups."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    order = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(order[:k])


def verify(score, post, initial, k, cap, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, cap)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()
    history = []
    for items, changes in frames:
        saved_items = tuple(x for x in items)
        saved_changes = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (k, cap, fields, items, actual, expected)
        assert len(stream) <= cap and len(stream._memo) <= cap
        assert stream._frame is None or len(stream._frame) <= cap
        assert sum(len(group.keys) for group in stream._groups.values()) <= cap
        history.append((items, saved_items, changes, saved_changes, actual, expected))
    for items, old_items, changes, old_changes, actual, expected in history:
        assert items == old_items and changes == old_changes
        assert actual == expected
    assert not supplied


def shared(x, read):
    return x * 2 + read("gain") + read("bias")


def threshold(raw):
    return int(raw >= 10)


def branching(x, read):
    if x < 0:
        return x
    route = read("route")
    name = "a" if (x & 1 and route & 1) else "b"
    value = read(name)
    if value % 3 == 1:
        return x + value + read("bias") + read(name)
    return x - value


def migrating(x, read):
    gain = read("gain")
    if x > 0 and gain % 2:
        return x + gain + read("bias")
    return x + gain


def hand():
    initial = {"gain": 0, "bias": 0}
    items = (5, 4, 4, 7, 3, 8, 5, 1)
    stream = kernel.make(shared, threshold, initial, 2, 12)
    signature = frozenset(initial)
    assert stream.apply(items, {}) == (0, 3)
    assert stream.apply(items, {"gain": 1}) == (0, 3)
    hidden = stream._groups[signature]
    assert hidden.before == {"gain": 0} and hidden.undo == {}
    assert stream.apply(items, {"gain": 0}) == (0, 3)
    assert hidden.before == {"gain": 1}
    assert stream.apply(items, {"gain": 2}) == (0, 1)
    crossing = stream._groups[signature]
    assert crossing.undo == {4: 0}
    assert stream.apply(items, {"gain": 0}) == (0, 3)
    assert crossing.undo == {4: 1}
    # Adding a key to a group must revoke its old inverse.
    assert stream.apply((4, 4, 3, 5, 7), {}) == (3, 4)
    assert stream.apply((9, 4, 3, 5, 7), {}) == (0, 3)
    assert crossing.before is None
    assert stream.apply((9, 4, 3, 5, 7), {"gain": 2}) == (0, 1)

    # A singleton group reverses while a different group merges into it.
    # Reversing again must now retrace both keys.
    migrating_frames = [((0,), {}), ((0,), {"gain": 3}), ((0, 1), {}),
                        ((0, 1), {"gain": 2}), ((0, 1), {"gain": 3}),
                        ((0,), {"bias": 7}), ((1, 0), {})]
    verify(migrating, lambda x: x, {"gain": 2, "bias": 5},
           None, 2, migrating_frames)

    # The last selected tie stays ahead of two new ties at later positions.
    late = (5, 7, 4, 4, 2)
    early = (4, 7, 5, 4, 2)
    frames = [(late, {}), (late, {"gain": 2}), (late, {"gain": 0}),
              (early, {}), (early, {"gain": 2}), (early, {"gain": 0}),
              (early, {"bias": 2}), (early, {"bias": 0, "gain": 2}),
              (early, {"bias": 1, "gain": 0}), (early, {"gain": 2})]
    for k in (None, 2, 5):
        verify(shared, threshold, initial, k, 8, frames)

    flags = {"route": 0, "a": 2, "b": 1, "bias": 0}
    keys = (1, 2, 3, 4, -1, 3)
    edits = [{}, {"bias": 1}, {"route": 1}, {"b": 4, "a": 1},
             {"route": 0}, {"a": 7}, {"route": 1}, {"route": 0}]
    frames = [(keys, change) for change in edits]
    frames.extend([((), {"route": 1}), ((), {"b": 7}), (keys, {})])
    verify(branching, threshold, flags, None, 8, frames)

    many = tuple(range(25)) + (21, 22)
    for top in (1, 3, 27):
        verify(lambda x: x, threshold, None, top, 4, [(many, {})])
        verify(lambda x: x, lambda v: -v, None, top, 30, [(many, {})])


def generated(rng, initial, k):
    huge = 1 << 231
    pool = tuple(range(-4, 12)) + (huge, -huge, 0, 3, 3, 7, 7)
    state = initial.copy() if initial else {}
    minimum = k or 0
    frames = []
    for i in range(30):
        phase = i % 10
        changes = {}
        if phase == 0:
            items = tuple(rng.choices(pool, k=26))
        elif phase == 4:
            items = tuple(rng.sample(items, len(items)))
        elif phase == 5:
            items = (3,) * minimum
        elif phase == 6:
            items = tuple(rng.choices(pool, k=rng.randint(minimum, 25)))
        elif phase == 8:
            items = (rng.choice(pool),) + items[1:]
        elif phase == 9:
            items = items[::-1]
        if state:
            if phase == 1:
                field = rng.choice(tuple(state))
                old = state[field]
                changes[field] = old + rng.choice((-3, -1, 1, 2))
                trial = changes[field]
            elif phase == 2:
                changes[field] = old
            elif phase == 3:
                changes[field] = trial
            elif phase == 4:
                changes = state.copy()
            elif phase in (5, 7):
                changes = {name: rng.choice(pool) for name in state}
            elif phase in (6, 9):
                changes[rng.choice(tuple(state))] = rng.choice(pool)
            state.update(changes)
        frames.append((items, changes))
    return frames


def main():
    hand()
    forms = (
        (lambda x: x * x - 7, lambda x: -x, None),
        (lambda x, read: x % 7, threshold, {}),
        (shared, threshold, {"gain": 0, "bias": 0}),
        (branching, lambda v: v * 3, {"route": 0, "a": 1, "b": 2, "bias": 1}),
    )
    rng = Random(17851)
    count = 0
    for score, post, fields in forms:
        for k in (None, 1, 3, 8):
            for cap in (0, 1, 5, 18, 48, 1 << 100):
                frames = generated(rng, fields, k)
                count += sum(len(items) for items, _ in frames)
                verify(score, post, fields, k, cap, frames)
    assert count < 78000


if __name__ == "__main__":
    main()
