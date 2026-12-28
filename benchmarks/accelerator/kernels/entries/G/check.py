"""Direct online differential checks and bounds on the two resident sets."""

from random import Random

import kernel


def plain(key):
    return key if key % 5 == 0 else key % 19 - 11


def watched(key, read):
    if key % 7 == 0:
        return key
    gate = (key + read("gate")) % 3
    if gate == 0:
        return key + read("left") + read("left")
    if gate == 1:
        return read("right") - key * read("scale")
    name = "left" if read("side") % 2 else "right"
    return read(name) + read("gate") - key


def project(value):
    return -value if value % 5 == 0 else (value % 13) // 3 - 3


def reference(items, fields, score, post, k):
    if fields is None:
        row = tuple(post(score(x)) for x in items)
    else:
        row = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return row
    positions = sorted(range(len(row)), key=lambda i: (-row[i], i))
    return tuple(positions[:k])


def invariants(engine, capacity):
    for layer in (engine, engine._post):
        keys = set(layer._ring)
        assert len(keys) == len(layer._ring) <= capacity
        assert keys == layer._credit.keys()
        assert layer._live.keys() <= keys
        assert all(0 <= credit <= 3 for credit in layer._credit.values())
    assert engine._post._live.keys() == engine._post._credit.keys()
    assert engine._reads.keys() <= engine._live.keys()
    forward = {(x, f) for x, fields in engine._reads.items() for f in fields}
    backward = {(x, f) for f, keys in engine._users.items() for x in keys}
    assert forward == backward


def replay(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()  # Exercise private ownership of the initial state.
    saved = []
    count = 0
    edits = {}
    for items, changes in frames:
        edits.clear()
        edits.update(changes)
        before = tuple(list(items))
        if fields is not None:
            fields.update(changes)
        want = reference(items, fields, score, post, k)
        got = engine.apply(items, edits)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (capacity, k, len(saved), got[:8], want[:8])
        assert edits == changes and items == before
        assert supplied is None or supplied == {}
        invariants(engine, capacity)
        saved.append((got, want))
        count += len(items)
    assert all(got == want for got, want in saved)
    return count


def hand():
    def choose(x, read):
        if x == 0:
            return 10
        field = "b" if read("which") else "a"
        return x + read(field) + read(field)

    view = kernel.make(choose, lambda x: x // 2, {"which": 0, "a": 3, "b": 5}, None, 4)
    first = view.apply((2, 0, 1, 2), {})
    assert first == (4, 5, 3, 4)
    assert view.apply((), {"which": 1, "b": -3}) == ()
    assert view.apply((1, 2, 0, 2), {"a": 11, "which": 1}) == (-3, -2, 5, -2)
    assert view._reads == {1: {"which", "b"}, 2: {"which", "b"}}
    assert view.apply((2, 1), {"b": 5}) == (6, 5)
    assert first == (4, 5, 3, 4)
    ranked = kernel.make(lambda x: x % 5, lambda x: -x, None, 3, 1)
    assert ranked.apply((4, 2, 1, 1, 6, 0), {}) == (5, 2, 3)
    return 16


def policy():
    view = kernel.make(lambda x: x + 10, lambda x: -x, None, None, 4)
    hot = (2, 5, 7, 11)
    sweep = tuple(range(1000, 1512)) + (1005, 1006, 5, 5)
    batches = (hot, hot * 12, sweep, hot[::-1], sweep[::-1], hot * 80)
    for row in batches:
        assert view.apply(row, {}) == tuple(-10 - x for x in row)
        invariants(view, 4)
        assert set(view._live) == set(hot)
        assert set(view._post._live) == {x + 10 for x in hot}

    # The evicted key still contributes a hit to the current answer.
    one = kernel.make(lambda x: x, lambda x: -x, None, None, 1)
    assert one.apply((1,), {}) == (-1,)
    for _ in range(2):
        assert one.apply((1, 2, 2, 2), {}) == (-1, -2, -2, -2)
    assert one._live == {2: -2}
    # Even an unretained sweep can have a small, reusable second stage.
    collapsed = kernel.make(lambda x: x % 3, lambda x: x + 1, None, None, 3)
    assert collapsed.apply(sweep, {}) == tuple(x % 3 + 1 for x in sweep)
    assert collapsed._live == {} and set(collapsed._post._live) == {0, 1, 2}
    return sum(map(len, batches)) + 9 + len(sweep)


def boundaries():
    # Two free slots, followed by one protected slot. Only the winning
    # prefix should acquire dependencies, including after the hand wraps.
    view = kernel.make(lambda x, read: x + read("shift"), lambda x: x,
                       {"shift": 5}, None, 3)
    assert view.apply((8,), {}) == (13,)
    assert view.apply((10, 11, 12, 13, 14), {}) == (15, 16, 17, 18, 19)
    assert view._users["shift"] == {8, 10, 11}
    assert view.apply((15, 16, 17, 18), {}) == (20, 21, 22, 23)
    assert view._users["shift"] == {8, 11, 15}
    assert view.apply((20, 21), {}) == (25, 26)
    assert view._users["shift"] == {8, 15, 20}
    assert view.apply((30, 31), {}) == (35, 36)
    assert view._users["shift"] == {15, 20, 30}
    assert view.apply((15, 20, 30), {"shift": 2}) == (17, 22, 32)
    invariants(view, 3)

    # At the bypass threshold, four possible hits in 64 positions.
    ident = kernel.make(lambda x: x, lambda x: x, None, None, 4)
    hot = (0, 1, 2, 3)
    assert ident.apply(hot, {}) == hot
    row = tuple(range(64))
    assert ident.apply(row, {}) == row
    assert ident._credit == dict.fromkeys(hot, 1)
    assert ident._post._credit == dict.fromkeys(hot, 1)

    # Equal large final scores straddle the heap and sort boundary.
    equal = kernel.make(plain, lambda _: -(1 << 321), None, 3, 2)
    for size in (48, 49):
        assert equal.apply(tuple(range(size)), {}) == (0, 1, 2)
    return 17 + 4 + 64 + 48 + 49


def generated(rng, initial, k):
    huge = (1 << 157) + 35
    pool = (-huge, -11, -2, -1, 0, 0, 2, 3, 4, 7, 8, huge)
    state = None if initial is None else initial.copy()
    items = ()
    for tick, size in enumerate((0, 5, 5, 59, 3, 16, 8, 0, 1, 32, 32, 11)):
        size = max(k or 0, size)
        if tick in (2, 10):
            items = items[::-1]
        elif tick in (3, 9):
            items = tuple(rng.sample(range(-2000, 2000), size))
        else:
            items = tuple(rng.choice(pool) for _ in range(size))
        edits = {}
        if state:
            if tick in (0, 4, 7):
                edits = {name: rng.choice(pool) for name in state}
            elif tick in (1, 10):
                edits = state.copy()
            elif tick in (2, 5, 8):
                edits = {"gate": state["gate"] + 1}
            elif tick == 6:
                edits = {"left": -huge, "side": huge}
            state.update(edits)
        yield items, edits


def main():
    total = hand() + policy() + boundaries()
    fields = {"gate": 0, "left": 3, "right": -1, "side": 1, "scale": 2}
    modes = ((plain, None), (watched, fields), (lambda x, read: plain(x), {}))
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in modes:
            for k in (None, 1, 3, 8):
                frames = tuple(generated(rng, initial, k))
                for cap in (0, 1, 3, 12, 64, 1 << 80):
                    total += replay(score, project, initial, k, cap, frames)

    # A small changing hot set alternates with cold sweeps and duplicate runs.
    rows = []
    for i in range(3):
        cold = tuple(range(i * 600, i * 600 + 513))
        rows.extend((((1, 3, 3, 5), {"gate": i}), (cold + (1, 3), {"left": i}),
                     ((5, 1, 3, 5) * 139, {}), ((5, 1, 3), {"scale": -i})))
    for k in (None, 3):
        total += replay(watched, project, fields, k, 5, rows)
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
