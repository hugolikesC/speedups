"""Deterministic differential checks, including admission and trace lifetimes."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        results = tuple(post(score(x)) for x in items)
    else:
        results = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return results
    return tuple(sorted(range(len(items)), key=lambda i: (-results[i], i))[:k])


def exact(answer, expected):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (answer, expected)


def storage(stream):
    cap = stream.capacity
    for bank in (stream.sources, stream.intermediate):
        assert len(bank.keep) <= cap
        assert bank.hot <= bank.keep and bank.grace <= bank.keep
    assert stream.converted.keys() == stream.intermediate.keep
    assert stream.values.keys() <= stream.sources.keep
    assert stream.deps.keys() <= stream.values.keys()
    for x, names in stream.deps.items():
        assert len(names) == len(set(names))
        assert all(x in stream.watch.get(name, ()) for name in names)
    for name, bucket in stream.watch.items():
        assert bucket and all(name in stream.deps[x] for x in bucket)
    if stream.last is not None:
        items, demand, answer = stream.last
        assert 0 < len(items) <= cap and len(answer) <= cap
        assert demand == set(items) and demand <= stream.values.keys()
        if stream.promoted:
            assert demand <= stream.sources.hot


def hand(saved):
    def score(x, read):
        if not x:
            return 0
        key = "right" if read("route") else "left"
        price = (2 * read(key) + read(key)) // 3
        return price if x > 0 else -price

    def post(value):
        return value // 10

    initial = {"left": 11, "right": 19, "route": 0, "quiet": 0}
    items = (1, -1, 1, 0)
    frames = (
        ({}, (1, -2, 1, 0), (0, 2, 3)),
        ({"route": 1}, (1, -2, 1, 0), (0, 2, 3)),
        ({"left": 84, "quiet": -7}, (1, -2, 1, 0), (0, 2, 3)),
        ({"right": -25}, (-3, 2, -3, 0), (1, 3, 0)),
        ({"left": 0, "route": 0, "right": -25}, (0, 0, 0, 0), (0, 1, 2)),
        ({"left": 10}, (1, -1, 1, 0), (0, 2, 3)),
    )
    for k in (None, 3):
        for cap in (0, 1, 3, 4, 17):
            original = initial.copy()
            engine = kernel.make(score, post, original, k, cap)
            assert original == initial
            original["route"] = 1
            fields = initial.copy()
            for index, (changes, values, ranked) in enumerate(frames):
                fields.update(changes)
                expected = values if k is None else ranked
                exact(direct(score, post, fields, items, k), expected)
                got = engine.apply(items, changes.copy())
                exact(got, expected)
                saved.append((got, expected))
                storage(engine)
                if cap >= 4 and index == 1:
                    assert set(engine.deps[1]) == {"route", "right"}
                    assert "left" not in engine.watch
                    assert 0 not in engine.deps


def pressure(saved):
    def reduce(x):
        return x % 1000

    def post(y):
        return y // 3

    hot = tuple(range(1, 7))
    new = tuple(range(71, 77))
    sweeps = (tuple(range(10, 50)), tuple(range(100, 140)))
    engine = kernel.make(reduce, post, None, None, 6)
    for seq in (hot, hot[::-1], *sweeps, hot, hot + new + new):
        got = engine.apply(seq, {})
        wanted = direct(reduce, post, None, seq, None)
        exact(got, wanted)
        saved.append((got, wanted))
        storage(engine)
        assert engine.values.keys() == set(new if len(seq) == 18 else hot)

    # Different source keys can still earn credit for the same post inputs.
    engine = kernel.make(reduce, post, None, 3, 6)
    for seq in (hot, tuple(x + 1000 for x in hot), *sweeps, tuple(x + 2000 for x in hot)):
        got = engine.apply(seq, {})
        wanted = direct(reduce, post, None, seq, 3)
        exact(got, wanted)
        saved.append((got, wanted))
        storage(engine)
        assert engine.converted.keys() == set(hot)


def watched_sweeps(saved):
    def sample(x, read):
        name = "a" if (x + read("route")) % 2 else "b"
        return x * read(name) + read(name)

    fields = {"route": 0, "a": 10, "b": 10, "unused": 0}
    hot = tuple(range(1, 7))
    first = tuple(range(10, 50))
    second = tuple(range(100, 140))
    frames = (hot, hot[::-1], first, second, hot, hot, hot, first, second,
              tuple(range(200, 240)))
    for k in (None, 2):
        data = fields.copy()
        engine = kernel.make(sample, band, fields, k, 6)
        for i, items in enumerate(frames):
            changes = {"unused": i}
            if i == 5:
                changes["route"] = 1
            if i == 6:
                changes["a"] = -2
            data.update(changes)
            expected = direct(sample, band, data, items, k)
            got = engine.apply(items, changes)
            saved.append((got, expected))
            exact(got, expected)
            storage(engine)
            assert "unused" not in engine.watch
            if i < 9:
                assert engine.values.keys() == set(hot)
                assert engine.watch["a"] == ({1, 3, 5} if i < 5 else {2, 4, 6})
            else:
                assert engine.values.keys().isdisjoint(hot)
    assert fields == {"route": 0, "a": 10, "b": 10, "unused": 0}


def routed(x, read):
    if x % 7 == 0:
        return x // 4
    selector = "route" + str(x % 4)
    offset = read(selector)
    field = "value" + str((x + offset) % 9)
    base = read(field)
    if read(selector) % 3 == 0:
        base += read("value" + str((base - x) % 9))
    if read(field) < 0:
        return base - read("bias")
    return base + x


def plain(x):
    return (x // 5) * (1 if x % 3 else -1)


def unwatched(x, read):
    return x // 4


def band(value):
    return value // 7


def randomized(saved):
    rng = Random(1)
    fields = {"route" + str(i): i for i in range(4)}
    fields.update({"value" + str(i): 11 * i - 53 for i in range(9)})
    fields.update({"bias": 3, "idle": 0, "spare": 1})
    huge = (1 << 230) + 97
    symbols = tuple(range(-13, 22)) + (huge, -huge, 10**85, -10**85)
    sizes = (8, 8, 8, 13, 0, 15, 16, 16, 24, 5, 7, 18, 28, 32, 32, 4, 13, 11)
    cases = ((plain, None), (unwatched, {}), (routed, fields))
    inputs = []
    for score, initial in cases:
        original = None if initial is None else initial.copy()
        for k in (None, 1, 4, 8):
            current = None if initial is None else initial.copy()
            engines = [kernel.make(score, band, initial, k, cap)
                       for cap in (0, 1, 3, 8, 16, 64)]
            prior = ()
            for t, size in enumerate(sizes):
                n = max(size, k or 0)
                if t % 7 == 0:
                    items = tuple(rng.choice(symbols) for _ in range(n))
                elif len(prior) == n:
                    items = prior if t % 3 else prior[::-1]
                elif n == 32:
                    items = tuple(range(31, -1, -1))
                else:
                    items = tuple(rng.choice(symbols[:5] + symbols[-4:]) for _ in range(n))
                changes = {}
                if current:
                    mode = t % 7
                    if mode == 1:
                        changes = {"idle": rng.choice(symbols), "spare": -t}
                    elif mode == 2:
                        changes = {"route1": rng.choice(symbols), "route3": t}
                    elif mode == 3:
                        changes = {name: rng.choice(symbols) for name in current}
                    elif mode == 4:
                        changes = {"value0": current["value0"], "bias": t}
                    elif mode == 5:
                        changes = {"value" + str(rng.randrange(9)): rng.choice(symbols)}
                    elif mode == 6:
                        changes = dict(current)
                    current.update(changes)
                expected = direct(score, band, current, items, k)
                inputs.append((items, tuple(list(items)), changes, changes.copy()))
                for engine in engines:
                    got = engine.apply(items, changes)
                    exact(got, expected)
                    storage(engine)
                    assert engine.fields == current
                    saved.append((got, expected))
                prior = items
        assert initial == original
    for items, before, changes, old in inputs:
        assert items == before and changes == old


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for the checks")
    saved = []
    hand(saved)
    pressure(saved)
    watched_sweeps(saved)
    randomized(saved)
    for answer, expected in saved:
        exact(answer, expected)
    assert len(saved) == 1387


if __name__ == "__main__":
    main()
