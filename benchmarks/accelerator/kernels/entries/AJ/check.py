"""Small deterministic checks of results, read paths and retention bounds."""

from random import Random

import kernel


def reference(score, post, fields, k, items):
    if fields is None:
        values = [post(score(i)) for i in items]
    else:
        values = [post(score(i, fields.__getitem__)) for i in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def audit_cache(engine, score, post, fields, capacity):
    # Inspect this implementation's private invariants separately from replies.
    memo = engine.values
    assert len(memo) <= capacity and len(memo.transformed) <= capacity
    assert memo.fields == fields and not memo.trace
    assert all(post(a) == b for a, b in memo.transformed.items())
    if engine.items is None:
        assert engine.positions is None and engine.reply is None
    else:
        assert capacity and len(engine.items) <= capacity
        assert all(x in memo for x in engine.items)
    assert memo.paths.keys() <= memo.keys()
    subscribers = {}
    for key, value in memo.items():
        reads = {}

        def observe(name):
            reads[name] = fields[name]
            return fields[name]

        raw = score(key) if fields is None else score(key, observe)
        assert post(raw) == value
        assert tuple(reads) == memo.paths.get(key, ())
        for name in reads:
            subscribers.setdefault(name, set()).add(key)
    assert memo.users == subscribers


def run(score, post, initial, k, capacity, frames, hand=None):
    supplied = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == state
    if supplied is not None:
        supplied.clear()  # Subsequent caller edits cannot affect the private copy.
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        before = changes.copy()
        old_items = tuple(list(items))
        if state is not None:
            state.update(before)
        expected = reference(score, post, state, k, items)
        actual = engine.apply(items, changes)
        assert old_items == items and changes == before
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (step, k, capacity, actual, expected)
        if hand is not None:
            assert actual == hand[step]
        saved.append((actual, expected))
        count += len(items)
        audit_cache(engine, score, post, state, capacity)
    for reply, expected in saved:
        assert reply == expected
    return len(saved), count


def select(x, read):
    if x < 0:
        return -x
    field = "hot" if read("route") else "cold"
    return read(field) + read(field) + x


def hand_checks():
    items = (0, 1, 0, -16, 2, -7, 1)
    initial = {"route": 0, "cold": 1, "hot": 6, "unused": -2}
    # Switching routes keeps the score identical. Only the subsequent hot
    # edit may affect the selected branch, even though cold now holds 100.
    updates = ({}, {"hot": 1, "unused": 7}, {"route": 1}, {"cold": 100},
               {"hot": 5}, {"hot": 4}, {"cold": 0, "route": 0})
    frames = tuple((items, c) for c in updates)
    a = (0, 0, 0, 4, 1, 1, 0)
    b = (2, 2, 2, 4, 3, 1, 2)
    full = (a, a, a, a, b, (2, 2, 2, 4, 2, 1, 2), (0, 0, 0, 4, 0, 1, 0))
    rank = ((3, 4, 5),) * 4 + ((3, 4, 0), (3, 0, 1), (3, 5, 0))
    for cap in (0, 1, 5, 7, 10):
        for k, expected in ((None, full), (3, rank)):
            yield run(select, lambda x: x // 4, initial, k, cap, frames, expected)


def sparse_rank():
    # A large tied group competes across the previous boundary in both directions.
    items = tuple(range(24)) + (9,) * 16 + tuple(range(24))
    initial = {str(i): 0 for i in range(25)}
    updates = ({}, {"9": 2}, {"0": 3, "9": 0}, {"10": 7}, {"10": -2},
               {"24": 100}, {"1": 5, "13": 5, "4": 7}, {"4": 0, "1": 0},
               {"2": 100, "13": -100}, {"0": 0, "2": -1}, {"20": -1})
    frames = tuple((tuple(list(items)), change) for change in updates)
    for k in (1, 5, 64, None):
        yield run(lambda x, read: read(str(x)), lambda x: x, initial, k, 64, frames)


def plain(x):
    return x // 5 if x % 3 else 2 - x


def independent(x, read):
    return plain(x)


def routed(x, read):
    if x % 7 == 0:
        return x // 2
    gate = "route" + str(x % 3)
    index = (x + read(gate) + read(gate)) % 9
    name = "cell" + str(index)
    level = read(name)
    if level < 0:
        return x + read("base") + read(name)
    if level % 3 == 0:
        return read("extra") - x
    return x - level + read(gate)


def project(x):
    return x // 6


def generated(rng, initial, k):
    fields = None if initial is None else initial.copy()
    pool = tuple(range(-9, 14)) + (-(1 << 220), 1 << 130, (1 << 200) + 1)
    previous = ()
    floor = k or 0
    for turn in range(24):
        if turn % 8 == 0:
            items = (7,) * floor
        elif turn % 8 == 1:
            items = tuple(rng.choice(pool) for _ in range(max(1, floor)))
        elif turn % 8 in (3, 4, 5):
            items = tuple(list(previous))
        elif turn % 8 == 6:
            items = previous[::-1]
        else:
            n = rng.randrange(max(floor, 8), 36)
            items = tuple(rng.choice(pool) for _ in range(n))
        changes = {}
        if fields:
            mode = turn % 8
            if mode == 0:
                names = tuple(fields)
            elif mode == 3:
                names = ("unused",)
            elif mode == 4:
                names = ("route0", "route1", "route2", "cell0")
            elif mode == 5:
                names = ("cell0", "cell3", "base", "extra")
            elif mode == 6:
                changes["base"] = fields["base"]
                names = ()
            elif mode == 7:
                names = ()
            else:
                names = (rng.choice(tuple(fields)),)
            for name in names:
                changes[name] = rng.choice(pool)
            fields.update(changes)
        yield items, changes
        previous = items


def main():
    tests = list(hand_checks()) + list(sparse_rank())
    names = (tuple("route" + str(i) for i in range(3))
             + tuple("cell" + str(i) for i in range(9)) + ("base", "extra", "unused"))
    fields = {name: i - 5 for i, name in enumerate(names)}
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, None), (independent, {}), (routed, fields)):
            for k in (None, 1, 5, 19):
                for cap in (0, 1, 5, 19, 50):
                    frames = generated(rng, initial, k)
                    tests.append(run(score, project, initial, k, cap, frames))
    count = sum(n for _, n in tests)
    assert count < 80000
    print("PASS", len(tests), "streams", sum(f for f, _ in tests), "frames", count, "items")
    print("Direct values, stable position ranks, retained answers, inputs, cache limits and read paths agree.")


if __name__ == "__main__":
    main()
