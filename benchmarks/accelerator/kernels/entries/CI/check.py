"""Bounded differential checks for all four online reply modes."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def same(actual, expected):
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected, (actual, expected)


def storage(engine, cap):
    # Check the actual banks and signature lifetime after each call.
    keys = set(engine.hot)
    assert keys.isdisjoint(engine.trial)
    keys.update(engine.trial)
    assert len(keys) <= cap and len(engine.posts) <= cap
    users = {}
    for bank in (engine.hot, engine.trial):
        for _, guard in bank.values():
            if guard is not None:
                users[guard] = users.get(guard, 0) + 1
    assert len(users) == len(engine.guards)
    for signature, guard in engine.guards.items():
        assert signature == guard.pairs and users[guard] == guard.users
    plan = engine.layout
    if plan is not None:
        assert 0 < len(plan.items) <= cap
        assert set(plan.items) == set(plan.values) <= keys
        observed = {}
        for guard, members in plan.members.items():
            for x in members:
                assert x not in observed
                observed[x] = guard
        for x in plan.values:
            value, guard = engine.hot[x] if x in engine.hot else engine.trial[x]
            assert value == plan.values[x] and observed.get(x) is guard


def exercise(score, post, initial, k, cap, frames, saved):
    original = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, cap)
    assert initial == original
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        actual = engine.apply(items, changes)
        same(actual, expected)
        assert (items, changes) == before and initial == original
        if fields is not None:
            assert engine.fields == fields and engine.fields is not initial
        storage(engine, cap)
        saved.append((actual, expected))


def simple(x, read):
    if x < 0:
        return x
    if x % 2 and read("switch"):
        return x + read("right")
    return x + read("left")


def hand(saved):
    data = {"left": 5, "right": -4, "switch": 0}
    items = (3, 2, 3, -2, 1)
    frames = [(items, {}), (items, {"switch": 1})]
    for k, expected in (
        (None, ((4, 3, 4, -1, 3), (-1, 3, -1, -1, -2))),
        (3, ((0, 2, 1), (1, 0, 2))),
    ):
        exercise(simple, lambda v: v // 2, data, k, 8, frames, saved)
        same(saved[-2][0], expected[0])
        same(saved[-1][0], expected[1])

    # A below-cutoff change can be skipped for ranking but must be saved
    # in case a later edit lowers the two leaders.
    def by_key(x, read):
        return read(("a", "b", "c", "d")[x])

    frames = [((0, 1, 2, 3), change) for change in
              ({}, {"c": 6}, {"a": 5, "b": 4}, {"d": 6}, {"a": 6}, {"c": 6})]
    exercise(by_key, int, {"a": 9, "b": 8, "c": -4, "d": 1}, 2, 4, frames, saved)
    same(saved[-4][0], (2, 0))
    same(saved[-1][0], (0, 2))
    exercise(int, lambda x: -(1 << 180), None, 3, 1,
             [((5, 5, -9, 0) * 16, {})], saved)
    same(saved[-1][0], (0, 1, 2))


def plain(x):
    return (x * x - 3 * x) // 7 if x % 5 else x % 13


def empty_watch(x, read):
    return plain(x)


def changing(x, read):
    if x % 11 == 0:
        return x
    switch = read("switch")
    if (x + switch) % 3 == 0:
        return x * read("factor") - read("switch")
    if read("route") <= 0:
        return read("left") + x // 3
    if x & 1:
        return read("right") - x + read("factor")
    return read("factor") - x + read("right")


def finish(raw):
    if raw % 13 == 0:
        return -(raw << 80)
    return (raw // 5) % 9 - 4


def distant(saved):
    # Same observations in different orders with a repeated read.
    def mix(x, read):
        if x % 2:
            return read("a") * x + read("b") + read("a")
        return read("b") + (x + 1) * read("a")

    data = {"a": 3, "b": 8, "other": 0}
    hot = (2, 3, 2, 5, 7, 3)
    frames = [(hot, {}), (hot, {"other": 7})]
    for step in range(4):
        sweep = tuple(range(100 + 23 * step, 123 + 23 * step))
        frames.append((sweep, {"a": 4 + step}))
    frames += [(hot[::-1], {"a": 3}), (hot, {}), (hot, {"b": 17})]
    for k in (None, 3):
        exercise(mix, finish, data, k, 8, frames, saved)
    engine = kernel.make(mix, finish, data, None, 8)
    data["a"] = 99
    for items, changes in frames[:6]:
        engine.apply(items, changes)
        assert set(hot) <= set(engine.hot)
        assert engine.layout.items == hot
        storage(engine, 8)
    same(engine.apply(hot, {"a": 3}), tuple(finish(3 * x + 11) for x in hot))
    assert len({engine.hot[x][1] for x in hot}) == 1
    # Touch one old key during another sweep. The prior layout must then
    # be released because that key can migrate to another signature.
    overlap = tuple(range(2, 25, 2))
    engine.apply(overlap, {"b": 23})
    assert engine.layout is None
    same(engine.apply(hot, {}), tuple(finish(3 * x + 26) for x in hot))
    storage(engine, 8)


def random_checks(saved):
    initial = {"switch": 0, "route": -1, "factor": 7, "left": 5, "right": -9, "idle": 4}
    big = (1 << 180) + 17
    count = 0
    for seed in (1, 2):
        rng = Random(seed)
        for k in (None, 1, 3, 8):
            rows = []
            current = initial.copy()
            core = (8, 1, -9, 1, -big, big, 0, 3, 2, 0, 4, 5)
            for step in range(18):
                if step in (0, 1, 2, 3, 4, 9, 11, 12, 17):
                    items = core
                elif step == 5:
                    items = tuple(rng.randrange(-6, 7) for _ in range(72))
                elif k is None and step in (6, 10):
                    items = ()
                elif step == 13:
                    items = core[::-1]
                elif step == 14:
                    items = (big,) * (k or 1)
                else:
                    size = rng.randrange(k or 1, 25)
                    items = tuple(rng.randrange(-45, 46) for _ in range(size))
                if step in (0, 11, 17):
                    change = {}
                elif step in (1, 13):
                    change = current.copy()
                elif step in (3, 6, 12, 15):
                    change = {name: rng.choice((-big, -1, 0, 1, 9, big))
                              for name in current}
                elif step == 4:
                    change = {"switch": 1, "route": 2}
                else:
                    change = {rng.choice(tuple(current)): rng.randrange(-10, 11)}
                current.update(change)
                rows.append((items, change))
            static = [(items, {}) for items, _ in rows]
            for score, fields, frames in ((plain, None, static), (empty_watch, {}, static),
                                          (changing, initial, rows)):
                for cap in (0, 1, 2, 7, 12, 96):
                    exercise(score, finish, fields, k, cap, frames, saved)
                    count += sum(len(items) for items, _ in frames)
    return count


def main():
    saved = []
    hand(saved)
    distant(saved)
    count = random_checks(saved)
    assert count + 1000 < 80_000
    for actual, expected in saved:
        same(actual, expected)
    return count, len(saved)


if __name__ == "__main__":
    main()
