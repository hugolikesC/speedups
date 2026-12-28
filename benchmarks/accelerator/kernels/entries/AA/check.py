"""Small differential checks for the online processor."""

from random import Random

import kernel


def reference(score, post, fields, k, items, changes):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        fields.update(changes)
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def storage(stream, capacity, items):
    sources = stream._sources
    assert len(sources) <= capacity and len(stream._posts) <= capacity
    if not capacity or len(items) > capacity:
        assert stream._last is None
    else:
        retained, block, active, values, _ = stream._last
        assert retained == items
        assert set(items).issubset(sources)
        assert set(active) == set(items)
        if values is not None:
            assert values == tuple(sources[x] for x in block)
    for x, fields in stream._deps.items():
        assert x in sources
        assert all(x in stream._users[f] for f in fields)
    for f, keys in stream._users.items():
        assert keys and all(f in stream._deps[x] for x in keys)


def exercise(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()
    saved = []
    total = 0
    for i, (items, changes) in enumerate(frames):
        before = tuple(list(items)), changes.copy()
        expected = reference(score, post, fields, k, items, changes)
        if hand is not None:
            assert expected == hand[i]
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (k, capacity, i, items, changes, got, expected)
        assert before == (items, changes)
        assert supplied is None or supplied == {}
        storage(stream, capacity, items)
        saved.append((got, expected))
        total += len(items)
    assert all(got == expected for got, expected in saved)
    return total


def identity(x):
    return x


def step(x):
    return int(x >= 10)


def hand_cases():
    def branch(x, read):
        if x == 0:
            return read("a" if read("route") == 0 else "b")
        return x

    state = {"route": 0, "a": 8, "b": 9}
    keys = (0, 11, 0, -2, 15, 10)
    frames = [(keys, delta) for delta in (
        {}, {"route": 1}, {"a": 100}, {"b": -1}, {"b": 10}
    )]
    total = 0
    for capacity in (0, 1, 6):
        total += exercise(branch, step, state, None, capacity, frames,
                          [(0, 1, 0, 0, 1, 1)] * 4 + [(1, 1, 1, 0, 1, 1)])
        total += exercise(branch, step, state, 3, capacity, frames,
                          [(1, 4, 5)] * 4 + [(0, 1, 2)])

    def variable(x, read):
        return read("v") if x == 4 else x

    keys = (100, 80, 4, 4)
    total += exercise(variable, identity, {"v": 4}, 2, 4,
                      [(keys, {"v": v}) for v in (4, 37, 80, 81)],
                      [(0, 1), (0, 1), (0, 1), (0, 2)])
    # Exercise a suppressed change followed by a different input order.
    total += exercise(variable, identity, {"v": 30}, 2, 4,
                      [((100, 80, 4, 4), {}), ((100, 80, 4, 4), {"v": 21}),
                       ((100, 80, 30, 30), {}), ((4, 100, 80, 30), {"v": 120})])
    total += exercise(lambda x, read: x, identity, {}, None, 1 << 120,
                      [((), {}), ((1,), {}), ((-1, 2, -1), {}), ((), {})])
    return total


def pattern_cases():
    period = (5, 5, 1, 9, 8)
    keys = period * 7 + period[:2]
    broken = keys[:22] + (19,) + keys[23:]
    assert kernel._block(keys) == period
    assert kernel._block(broken) == broken
    total = 0
    for k in (None, 1, 3, 14, 15, 29, len(keys)):
        for cap in (0, 4, 37):
            total += exercise(identity, lambda x: x // 4, None, k, cap,
                              [(seq, {}) for seq in
                               (keys, keys, broken, (4,) * 37, keys[::-1])])
    for k in (None, 1, 6, 37, 75):
        total += exercise(identity, step, None, k, 80,
                          [(tuple(range(start, start + 75)), {})
                           for start in (0, 1, 21, 34, -60, -63, -80)])
    # Unique keys yield repeated final scores, including a partial tail.
    for k in (18, 36, 67):
        total += exercise(identity, lambda x: (x % 5) // 2, None, k, 67,
                          [(tuple(range(start, start + 67)), {})
                           for start in (0, 5, 8)])
    # The post values of the block have a shorter apparent period that
    # fails at the boundary where a full source block starts again.
    block = tuple(range(35))
    total += exercise(identity, lambda x: x % 2, None, 61, 120,
                      [(block * 3 + block[:8], {})])
    return total


def watched(x, read):
    if x % 5 == 0:
        return x
    gate = read("gate")
    if (x + gate) % 2:
        amount = read("left")
        return x + amount + read("gate")
    amount = read("right")
    return x - amount * read("multiplier") if amount > 0 else x + amount


def random_frames(rng, k, initial):
    big = 1 << 600
    pool = list(range(-12, 24)) + [big, -big, big + 1, -(1 << 302)]
    state = None if initial is None else initial.copy()
    frames = []
    for i in range(28):
        n = rng.randint(k or 0, 45)
        if i % 7 == 0:
            items = () if k is None and i == 0 else tuple(rng.choices(pool, k=n))
        elif i % 7 == 2:
            items = items[1:] + items[:1]
        elif i % 7 == 3:
            base = tuple(rng.choices(pool, k=rng.randint(1, 7)))
            items = (base * (1 + n // len(base)))[:n]
        elif i % 7 == 5:
            items = tuple(rng.choices(pool, k=n))
        # Remaining frames preserve order while fields can change.
        changes = {}
        if state is not None:
            if i % 6 == 1:
                changes = {"gate": 1 - state["gate"]}
            elif i % 6 == 2:
                changes = {f: rng.choice(pool) for f in state}
            elif i % 6 == 3:
                changes = state.copy()
            elif i % 6 == 4:
                changes = {"right": rng.choice(pool)}
            elif i % 6 == 5:
                changes = {"left": rng.choice(pool), "gate": rng.randint(-2, 2)}
            state.update(changes)
        frames.append((items, changes))
    return frames


def randomized():
    total = 0
    initial = {"gate": 0, "left": 4, "right": 3, "multiplier": 2}
    for seed in (1, 2):
        rng = Random(seed)
        post = step if seed == 1 else identity
        for score, state in ((lambda x: x * 3 - 1, None), (watched, initial)):
            for k in (None, 1, 4, 9):
                frames = random_frames(rng, k, state)
                for capacity in (0, 1, 7, 64):
                    total += exercise(score, post, state, k, capacity, frames)
    return total


if __name__ == "__main__":
    total = hand_cases() + pattern_cases() + randomized()
    assert total < 80000
