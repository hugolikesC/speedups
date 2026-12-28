"""Small deterministic differential checks for the stream contract."""

from random import Random

import kernel


def _direct(items, fields, score, post, k):
    if fields is None:
        final = tuple(post(score(x)) for x in items)
    else:
        final = tuple(post(score(x, fields.__getitem__)) for x in items)
    order = sorted(range(len(items)), key=lambda i: (-final[i], i))
    return final, order, final if k is None else tuple(order[:k])


def _state(engine, fields, items, final, order, k, capacity):
    # White-box invariants supplement the independent result calculation.
    assert engine._fields == fields
    assert len(engine._values) <= capacity
    assert len(engine._posts) <= capacity
    assert engine._items is None or (engine._items == items and len(items) <= capacity)
    if engine._items is None:
        assert engine._reply is engine._positions is engine._head is engine._bound is None
    if engine._head is not None:
        floor, end = engine._bound
        qualifiers = [i for i in order if (final[i], -i) >= (floor, -end)]
        assert engine._head == qualifiers and k <= len(qualifiers) <= 2 * k
    expected = dict(zip(items, final))
    assert all(expected[x] == value for x, value in engine._values.items())
    assert engine._owner.keys() == (engine._values.keys() if fields is not None else set())
    reverse = {}
    members = {}
    for signature, (names, group) in engine._groups.items():
        assert signature == names and group
        for field in names:
            reverse.setdefault(field, {})[names] = None
        for key in group:
            assert key not in members
            members[key] = names
    assert reverse == engine._watch and members == engine._owner


def _exercise(score, post, initial, frames, k, capacity):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()
    history = []
    for items, changes in frames:
        snapshot = changes.copy()
        if fields is not None:
            fields.update(changes)
        final, order, expected = _direct(items, fields, score, post, k)
        reply = engine.apply(items, changes)
        assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert reply == expected, (items, changes, k, capacity, reply, expected)
        assert changes == snapshot
        _state(engine, fields, items, final, order, k, capacity)
        history.append((reply, expected, changes, snapshot))
    for reply, expected, changes, snapshot in history:
        assert reply == expected and changes == snapshot
    return sum(len(items) for items, _ in frames)


def _hand():
    def switched(x, read):
        if not x:
            return 6
        field = ("left", "right")[(x + read("route")) % 2]
        return read(field) + read(field)

    initial = {"left": 4, "right": 5, "route": 0}
    inputs = (2, 1, 0, 3, 2, 1)
    frames = [(inputs, {}), (inputs, {"route": 1}), (inputs, {"left": 8}),
              (inputs, {"right": 2, "left": 2})]
    mapped = ((2, 2, 1, 2, 2, 2), (2, 2, 1, 2, 2, 2),
              (2, 4, 1, 4, 2, 4), (1, 1, 1, 1, 1, 1))
    ranked = ((0, 1), (0, 1), (1, 3), (0, 1))
    for k, expected in ((None, mapped), (2, ranked)):
        stream = kernel.make(switched, lambda raw: raw // 4, initial, k, 6)
        assert tuple(stream.apply(*frame) for frame in frames) == expected
    return 2 * len(inputs) * len(frames)


def _reserves():
    # Deplete the initial reserves, then cross the boundary with a duplicate
    # run longer than the whole window. Resolve earlier and later ties.
    items = tuple(range(10)) + (10,) * 10 + tuple(range(11, 31))
    initial = {str(i): 0 for i in range(31)}
    patches = ({}, {0: -1, 2: -1}, {3: -1}, {1: -1}, {10: 5}, {7: 5},
               {8: 5}, {9: 5}, {10: 0}, {5: 5}, {10: 5}, {28: 5},
               {9: -(1 << 256)}, {0: 1 << 260}, {5: -1, 7: -1, 8: -1})
    frames = [(items, {str(x): v for x, v in change.items()}) for change in patches]
    frames.extend(((items[::-1], {}), (items[4:], {"10": -2}),
                   ((28,) * 4 + items[4:], {}), (items, {"10": 5})))
    return _exercise(lambda x, read: read(str(x)), lambda raw: raw, initial, frames, 3, 40)


def _watch(x, read):
    if x % 7 == 0:
        return x
    if x % 5 == 0:
        return read("fixed") - x
    switch = read("switch")
    name = ("a", "b", "c")[(x + switch) % 3]
    v = read(name)
    if v < 0:
        return v + read("offset") + x % 6
    if v % 2:
        return read(name) + read("switch") - x % 5
    return v + x % 4


def _project(x):
    return x if abs(x) > 10**9 else x // 4


def _frames(rng, initial, k):
    huge = 1 << 225
    choices = tuple(range(-9, 11)) + (huge, -huge, huge + 2)
    fields = dict(initial or {})
    keys = list(choices[:12]) + [0, -1, huge, huge, -huge]
    frames = []
    for i in range(32):
        if i in (2, 9, 18, 31):
            rng.shuffle(keys)
        elif i in (5, 16, 26):
            keys.insert(rng.randrange(len(keys) + 1), rng.choice(choices))
        elif i in (7, 17, 28):
            del keys[rng.randrange(len(keys))]
        elif i in (10, 20):
            keys = [rng.choice(choices)] * (k or 0)
        elif i in (12, 22):
            keys = [rng.choice(choices) for _ in range(rng.randint(13, 24))]
        elif i in (4, 15, 30):
            keys[rng.randrange(len(keys))] = rng.choice(choices)

        changes = {}
        if fields:
            if i % 7 == 1:
                changes = {field: rng.choice(choices) for field in fields}
            elif i % 7 == 2:
                changes = {"switch": fields["switch"], "a": fields["a"]}
            elif i % 7 == 3:
                changes = {"unused": i}
            elif i % 7:
                changes = {rng.choice(tuple(fields)): rng.choice(choices)}
            fields.update(changes)
        frames.append((tuple(keys), changes))
    return frames


def main():
    count = _hand() + _reserves()
    fields = {"a": 0, "b": 1, "c": -1, "offset": 3,
              "switch": 0, "fixed": -8, "unused": 100}
    modes = ((None, lambda x: x * 3 - 5), ({}, lambda x, read: x // 2),
             (fields, _watch))
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in modes:
            for k in (None, 1, 5):
                frames = _frames(rng, initial, k)
                for capacity in (0, 1, 7, 17, 64):
                    count += _exercise(score, _project, initial, frames, k, capacity)
    assert 0 < count < 80000
    return count


if __name__ == "__main__":
    main()
