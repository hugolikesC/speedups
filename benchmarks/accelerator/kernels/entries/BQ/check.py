"""Bounded differential tests for online maps, subscriptions and ranking."""

from random import Random

import kernel


_BIG = 1 << 211


def direct(score, post, fields, key):
    reads = set()

    def read(name):
        reads.add(name)
        return fields[name]

    raw = score(key) if fields is None else score(key, read)
    return post(raw), reads


def storage(engine, score, post, state, cap):
    assert engine._fields == state
    assert len(engine._values) <= cap and len(engine._posts) <= cap
    assert tuple(engine._fifo) == tuple(engine._posts)
    assert all(post(raw) == final for raw, final in engine._posts.items())
    if state is None or not cap:
        assert not engine._paths and not engine._users
    else:
        assert engine._paths.keys() == engine._values.keys()
        subscribers = {f: set() for f in state}
        for key, cached in engine._values.items():
            value, reads = direct(score, post, state, key)
            assert cached == value and len(engine._paths[key]) == len(reads)
            for field in reads:
                subscribers[field].add(key)
        assert subscribers == engine._users
    if engine._frame is not None:
        items, slots, values, ranking, reply = engine._frame
        assert cap and len(items) <= cap and len(reply) <= cap
        assert all(key in engine._values for key in items)
        if slots is not None:
            assert values == [engine._values[key] for key in items]
        if ranking is not None and ranking.rare is not None:
            assert ranking.rare == {i for i, x in enumerate(values) if x != ranking.base}


def exercise(score, post, initial, k, capacity, frames, manual=()):
    source = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, source, k, capacity)
    assert source == initial
    if source:
        source.clear()  # The caller is free to change its own dict after make.
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        before = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        values = tuple(direct(score, post, state, x)[0] for x in items)
        want = values if k is None else tuple(
            sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        got = engine.apply(items, changes)
        assert (items, changes) == before and source == (None if initial is None else {})
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (step, k, capacity, got, want)
        if manual:
            assert got == manual[step]
        storage(engine, score, post, state, capacity)
        saved.append((got, want))
        count += len(items)
    for answer, expected in saved:
        assert answer == expected
    return count


def hand():
    def switch(x, read):
        if x < 0:
            return x
        field = "left" if read("gate") else "right"
        return x + (read(field) + read(field)) // 2

    start = {"gate": 1, "left": 4, "right": 4}
    items = (5, -1, 5, 1, 12, 0)
    frames = tuple((items, changes) for changes in
                   ({}, {"gate": 0}, {"left": 40}, {"right": 5},
                    {"left": 0, "gate": 1, "right": 12}))
    first = (0, -1, 0, 0, 1, 0)
    second = (1, -1, 1, 0, 1, 0)
    rank1, rank2 = (4, 0, 2, 3), (0, 2, 4, 3)
    count = 0
    for k, expected in ((None, (first, first, first, second, first)),
                        (4, (rank1, rank1, rank1, rank2, rank1))):
        for cap in (0, 1, 5, 6):
            count += exercise(switch, lambda x: x // 10, start, k, cap, frames, expected)
    return count


def plateau():
    def score(x, read):
        return read("f" + str(x)) if 0 <= x < 12 else read("common")

    initial = {"f" + str(i): 0 for i in range(12)}
    initial["common"] = 0
    keys = list(range(100, 260))
    for x, pos in enumerate((80, 159, 158, 0, 1, 78, 9, 102, 11, 15, 18, 141)):
        keys[pos] = x
    keys[2] = 3
    items = tuple(keys)
    changes = ({}, {"f0": _BIG}, {"f1": -_BIG}, {"f2": -_BIG - 1},
               {"f3": _BIG}, {"f0": 0, "f1": _BIG}, {"f3": -_BIG},
               {"f0": -1, "f1": 0, "f2": 0, "f3": 0},
               {"f" + str(i): i + 3 for i in range(12)}, {"common": _BIG},
               initial.copy(), {"common": 2}, {"f1": 3}, {"f1": 4})
    frames = tuple((items, change) for change in changes)
    return sum(exercise(score, lambda x: x // 3, initial, k, 160, frames)
               for k in (None, 1, 131, 159, 160))


def conditional(x, read):
    if x % 5 == 0:
        return x
    mode = read("mode")
    if mode % 3 == 0:
        return read("base")
    branch = read("a" if x % 2 else "b")
    if branch > 0:
        return read("mode") + branch + x * read("gain")
    if mode % 3 == 1:
        return read("base") + x
    return branch - x


def randomized():
    rng = Random(2)
    count = 0
    population = (-_BIG, _BIG, _BIG + 1, -5, -3, -1, 0, 1, 2, 3, 4, 5, 7, 11, 12)
    initial = dict(mode=1, a=-3, b=5, base=0, gain=4, unused=13)
    for score, fields in ((lambda x: x * 3 - 1, None),
                          (lambda x, read: 3 - x, {}), (conditional, initial)):
        for k in (None, 1, 6, 24):
            for cap in (0, 1, 5, 24, 64, _BIG):
                items = ()
                updates = []
                for step in range(16):
                    if step % 4 == 0:
                        n = (k or 0) + rng.randrange(24)
                        if k is None and step == 0:
                            n = 0
                        items = tuple(rng.choice(population) for _ in range(n))
                    elif step % 4 == 2:
                        items = items[::-1]
                    else:
                        items = tuple(list(items))
                    edits = {}
                    if fields:
                        if step % 5 == 1:
                            edits = {f: rng.choice(population) for f in fields}
                        elif step % 5 == 2:
                            edits = updates[-1][1].copy()
                        elif step % 5 == 3:
                            edits = {"mode": rng.randrange(-3, 4)}
                        elif step % 5 == 4:
                            edits = {rng.choice(tuple(fields)): rng.choice(population)}
                    updates.append((items, edits))
                count += exercise(score, lambda raw: raw // 4, fields, k, cap, updates)
    return count


def main():
    total = hand() + plateau() + randomized()
    assert 0 < total < 80000


if __name__ == "__main__":
    main()
