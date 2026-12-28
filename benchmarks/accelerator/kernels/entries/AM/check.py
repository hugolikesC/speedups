"""Small differential and retention checks for the online kernel."""

from random import Random

import kernel


def reference(score, post, fields, k, items):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def same(got, want):
    assert type(got) is tuple and all(type(v) is int for v in got)
    assert got == want, (got, want)


def bounds(stream, capacity):
    cache = stream.values
    assert len(cache) <= capacity and len(cache.posts) <= capacity
    if stream.last is not None:
        assert capacity and len(stream.last) <= capacity
        assert set(stream.last) <= cache.keys()
        assert len(stream.answer) <= capacity
    else:
        assert stream.members is None and stream.answer is None
    if stream.members is not None:
        assert set(stream.members) == set(stream.last)
    if stream.positions is not None:
        assert sum(map(len, stream.positions.values())) == len(stream.last)
        for key, positions in stream.positions.items():
            assert positions == [i for i, x in enumerate(stream.last) if x == key]
    index = cache.paths
    if index is None:
        return
    assert not index.seen
    assert len(index.groups) <= 2 * capacity + 8
    assert index.empty == sum(not g for g in index.groups.values())
    assert index.edges == sum(len(p) for p in index.groups)
    subscribers = [x for group in index.groups.values() for x in group]
    assert len(set(subscribers)) == len(subscribers)
    assert set(subscribers) <= cache.keys()
    assert set(index.directory) == {f for path in index.groups for f in path}
    if index.indexed:
        for f, linked in index.directory.items():
            assert linked == [g for path, g in index.groups.items() if f in path]


def exercise(score, post, initial, k, capacity, sequence):
    state = None if initial is None else initial.copy()
    caller = None if initial is None else initial.copy()
    stream = kernel.make(score, post, caller, k, capacity)
    assert caller == state
    if caller is not None:
        caller.clear()
    saved = []
    total = 0
    for items, updates in sequence:
        changes = updates.copy()
        copy = tuple(x for x in items)
        if state is not None:
            state.update(updates)
        expected = reference(score, post, state, k, items)
        got = stream.apply(items, changes)
        assert changes == updates and items == copy
        same(got, expected)
        saved.append((got, expected))
        changes.clear()
        bounds(stream, capacity)
        total += len(items)
    for got, want in saved:
        same(got, want)
    return total


def hand():
    def score(x, read):
        if not x:
            return 1
        name = "right" if read("route") else "left"
        return x + read(name) + read("route")

    initial = {"route": 0, "left": 4, "right": -2, "extra": 30}
    items = (1, 0, 1, 4, 2)
    changes = ({}, {"extra": 2}, {"route": 1, "right": 3}, {"left": -20},
               {"right": -5}, {"right": -5})
    for k in (None, 3):
        stream = kernel.make(score, lambda x: x // 3, initial, k, 5)
        before = (1, 0, 1, 2, 2) if k is None else (3, 4, 0)
        after = (-1, 0, -1, 0, -1) if k is None else (1, 3, 0)
        saved = [stream.apply(items, change) for change in changes]
        for i, reply in enumerate(saved):
            same(reply, before if i < 4 else after)
    return len(changes) * len(items) * 2


def phases():
    def score(x, read):
        if x < 0:
            return x
        name = "f" + str(12 * read("route") + x % 12)
        return read(name) + 2 * read(name) + x + read("route")

    state = {"route": 0, "idle": 10}
    state.update(("f" + str(i), i) for i in range(48))
    items = tuple(range(-1, 24)) * 2
    changes = [{"idle": i} for i in range(5)]
    changes += [{"f0": i} for i in range(1, 6)]
    changes += [{"route": 1, "f1": 100}, {"f17": 500}, {"route": 0},
                {"f17": -3}, {"route": 2}, {"route": 3}, {"route": 2},
                {"route": 0, "f24": -9, "f25": -10}]
    frames = [(items, updates) for updates in changes]
    frames.extend([(items[::-1], {}), (items[4:], {"f10": 60}),
                   (items[4:], {"f1": 60}), (items, {"route": 1})])
    count = 0
    for k in (None, 5):
        count += exercise(score, lambda x: x // 8, state, k, 64, frames)

    # Unused writes do not build the index. Sparse conflicts do, and
    # path oscillation can reuse links until stale paths outnumber live ones.
    stream = kernel.make(score, abs, state, None, 64)
    paths = stream.values.paths
    for i, (keys, updates) in enumerate(frames):
        stream.apply(keys, updates)
        bounds(stream, 64)
        count += len(keys)
        if i == 4:
            assert not paths.indexed and paths.credit == 0
        if i == 9:
            assert paths.indexed and paths.edges == 24
        if i == 10:
            assert paths.empty == 12
        if i == 14:
            assert paths.empty == 0 and len(paths.groups) == 12
    return count


def repairs():
    def score(x, read):
        return read(str(x)) if x < 6 else -x

    initial = {str(i): 100 - i for i in range(6)}
    keys = tuple(range(72)) + (0, 0, 1, 2, 2, 4, 0, 2)
    # Promote a key with several positions, move through ties and then
    # demote past an unchanged runner-up, which requires a full selection.
    updates = ({}, {"0": 101}, {"0": 102}, {"0": 103}, {"2": 110},
               {"3": 110}, {"0": 110}, {"0": -400}, {"1": 110, "2": -500},
               {"2": 109, "5": 109}, {"4": 109}, {"4": 110}, {"3": -1})
    frames = [(keys, change) for change in updates]
    frames += [(keys[::-1], {}), (keys[1:], {"0": 180})]
    total = 0
    for k in (None, 1, 2, 5):
        total += exercise(score, abs, initial, k, 80, frames)
        total += exercise(score, lambda v: v, initial, k, 80, frames)
    # A long run of duplicates can require a dense map refresh.
    repeated = (0,) * 68 + tuple(range(12))
    total += exercise(score, abs, initial, None, 80,
                      [(repeated, change) for change in updates])
    return total


def routed(x, read):
    if x % 7 == 0:
        return 3 * x - 9
    switch = "switch" + str(x % 3)
    lane = read(switch) % 4
    value = "value" + str(lane)
    base = read(value)
    if (base + x) % 3:
        amount = read("offset") + read(value)
    else:
        amount = read("value" + str((lane + 1) % 4))
    return base - x + amount + read(switch)


def random_checks():
    big = 1 << 187
    total = 0
    initial = {"switch0": 1, "switch1": 2, "switch2": 0, "offset": -15,
               "value0": big, "value1": 5, "value2": -8, "value3": 19,
               "ignored": 0}
    modes = ((lambda x: x * 5 - 8, None), (routed, initial),
             (lambda x, read: x // 3, {}))
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in modes:
            for k in (None, 1, 4):
                for cap in (0, 1, 5, 13, 32):
                    frames = []
                    current = dict(fields or {})
                    for turn in range(32):
                        cycle = turn % 8
                        if cycle == 0:
                            size = rng.randrange(k or 0, 22)
                            keys = tuple(rng.choice((big, -big, -1, 0, 3, 3, 8, 9,
                                                     rng.randrange(-20, 31)))
                                         for _ in range(size))
                        elif cycle == 3:
                            keys = tuple(reversed(keys))
                        elif cycle == 5:
                            keys = tuple(range(turn - 11, turn + 9))
                        elif cycle == 6:
                            keys = (0,) * (k or 0)
                        elif cycle == 7:
                            keys = (big, 3, big, -big) * 3

                        changes = {}
                        if fields:
                            if cycle == 1:
                                changes = {"ignored": turn + 10, "switch1": current["switch1"]}
                            elif cycle == 2:
                                changes = {"switch0": turn // 8, "value3": 10 - turn}
                            elif cycle == 3:
                                changes = {"value2": rng.randrange(-100, 100)}
                            elif cycle == 4:
                                changes = {name: rng.choice((-big, big, rng.randrange(-9, 12)))
                                           for name in current}
                            elif cycle == 6:
                                changes = {"offset": turn * 13}
                            current.update(changes)
                        frames.append((keys, changes))
                    total += exercise(score, lambda x: x // 5, fields, k, cap, frames)
    return total


def main():
    count = hand() + phases() + repairs() + random_checks()
    assert 0 < count < 80000


if __name__ == "__main__":
    main()
