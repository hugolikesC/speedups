"""Small deterministic comparisons with fresh computation and a full sort."""

from random import Random

import kernel


def plain(x):
    if abs(x) > 100:
        return x
    return (x % 13) - 6


def constant_fields(x, read):
    return plain(x)


def watched(x, read):
    if x % 5 == 0:
        return plain(x)
    switch = read("switch")
    selected = "left" if (x + switch) & 1 else "right"
    value = read(selected)
    if (value + x) % 3:
        value += read("bonus")
    if x % 3:
        value -= read(selected)
    return value + plain(x) + read("switch")


def post(v):
    return v // 3 if v % 5 else -v


def direct(score, project, fields, items, k):
    if fields is None:
        values = tuple(project(score(x)) for x in items)
    else:
        values = tuple(project(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def verify_retention(stream, limit):
    src = stream.sources
    for store in (src, src.posts):
        assert len(store) <= limit and not store.overflow
        assert store.hits <= store.keys()
        if store.ring is not None:
            assert set(store.ring) == set(store)
            assert all(0 <= credit <= 2 for credit in store.ring.values())
            assert store.depleted == sum(c == 0 for c in store.ring.values())
        else:
            assert store.depleted == 0
    assert not src.names
    assert src.forward.keys() <= src.keys()
    assert {(x, name) for x, names in src.forward.items() for name in names} == {
        (x, name) for name, keys in src.reverse.items() for x in keys}
    if stream.saved is not None:
        items, answer = stream.saved
        assert limit and len(items) <= limit and len(answer) <= limit
        assert set(items) <= src.keys()


def run(score, project, initial, k, limit, sequence):
    fields = None if initial is None else initial.copy()
    given = None if initial is None else initial.copy()
    stream = kernel.make(score, project, given, k, limit)
    assert given == initial
    if given is not None:
        given.clear()
    saved = []
    total = 0
    for j, (items, changes) in enumerate(sequence):
        untouched = (tuple(list(items)), changes.copy())
        if fields is not None:
            fields.update(changes)
        expected = direct(score, project, fields, items, k)
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(y) is int for y in answer)
        assert answer == expected, (j, k, limit, items, changes, answer, expected)
        assert (items, changes) == untouched
        verify_retention(stream, limit)
        saved.append((answer, expected))
        total += len(items)
    for answer, expected in saved:
        assert answer == expected
    return total


def hand():
    def select(i, read):
        if not i:
            return -90
        return read("a" if read("flag") else "b") + i

    def band(v):
        return v // 10

    inputs = (2, 2, 13, 0, 1)
    fields = {"a": 18, "b": 0, "flag": 1}
    frames = ((inputs, {}), (inputs, {"b": 19}), (inputs, {"flag": 0, "b": 8}),
              (inputs, {"b": 8}), (inputs, {"a": 31, "flag": 1}))
    engine = kernel.make(select, band, fields, 3, 4)
    results = tuple(engine.apply(items, updates) for items, updates in frames)
    assert results == ((2, 0, 1),) * 5
    ordered = kernel.make(select, band, fields, None, 4)
    saved = tuple(ordered.apply(items, updates) for items, updates in frames)
    assert saved == ((2, 2, 3, -9, 1), (2, 2, 3, -9, 1),
                     (1, 1, 2, -9, 0), (1, 1, 2, -9, 0), (3, 3, 4, -9, 3))
    total = 2 * len(frames) * len(inputs)
    for cap in (0, 1, 3, 4):
        for k in (None, 3, 5):
            total += run(select, band, fields, k, cap, frames)
    return total


def random_checks(seed):
    rng = Random(seed)
    big = 1 << 210
    pool = tuple(range(-16, 19)) + (big, -big, big + 1, 7 - big)
    settings = {"switch": 0, "left": -8, "right": big, "bonus": 2, "unused": 3}
    total = 0
    for fn, initial in ((plain, None), (constant_fields, {}), (watched, settings)):
        for k in (None, 1, 2, 9):
            sequence = []
            for t in range(20):
                n = rng.randrange(k or 0, 29)
                if t == 0 and k is None:
                    n = 0
                if t == 3:
                    n = 97
                if t in (6, 7, 8):
                    items = sequence[-1][0]
                else:
                    source = pool[:5] if t % 3 == 1 else pool
                    items = tuple(rng.choice(source) for _ in range(n))
                changes = {}
                if initial:
                    if t % 5 == 1:
                        changes = {name: rng.choice(pool) for name in initial}
                    elif t % 5 == 2:
                        changes = sequence[-1][1].copy()
                    elif t % 5 == 3:
                        changes = {"switch": t, "left": -big + t}
                    elif t % 5 == 4:
                        changes = {rng.choice(tuple(initial)): rng.choice(pool)}
                sequence.append((items, changes))
            for cap in (0, 1, 4, 11, 40, big):
                total += run(fn, post, initial, k, cap, sequence)
    return total


def identity(x):
    return x


def switching():
    # A branch change can leave all answers equal while changing which future
    # edits matter. Include admissions after the previous credits run out.
    def gated(x, read):
        side = "a" if read("gate") else "b"
        return x + read(side) + read(side)

    old, new = (2, 3), (4, 5)
    frames = ((old, {}), (old + new, {}), (new, {}), (new, {}),
              (new, {"gate": 1}), (new, {"b": 7}), (new, {"a": -3}),
              (new + old, {"a": -3}), ((), {"a": 11}), (new, {}))
    return run(gated, identity, {"gate": 0, "a": 2, "b": 2}, None, 2, frames)


def scans():
    size, rounds = 16, 12
    total = 0
    for width in (size - 1, size + 1, 2 * size):
        stream = kernel.make(identity, identity, None, None, size)
        misses = 0
        for _ in range(rounds):
            for x in range(width):
                misses += int(x not in stream.sources)
                assert stream.apply((x,), {}) == (x,)
                total += 1
        assert misses == width + (rounds - 1) * max(0, width - size)
        verify_retention(stream, size)
        print("period", width, "requests", width * rounds, "source misses", misses)

    short, long = tuple(range(size - 1)), tuple(reversed(range(size + 1)))
    total += run(identity, identity, None, 4, size, ((short, {}), (long, {})) * rounds)

    # Repeated hot sets separated by long one-use sweeps, then a phase change.
    hot = tuple(range(size))
    stream = kernel.make(identity, identity, None, None, size)
    for j in range(6):
        cold = tuple(range(100 + j * 100, 185 + j * 100))
        for keys in (hot, cold):
            assert stream.apply(keys, {}) == keys
            verify_retention(stream, size)
            total += len(keys)
        assert set(stream.sources) == set(hot)
    fresh = tuple(range(900, 900 + size))
    for _ in range(4):
        assert stream.apply(fresh, {}) == fresh
        total += size
    assert set(stream.sources) == set(fresh)
    return total


if __name__ == "__main__":
    total = hand() + switching() + random_checks(1) + random_checks(2) + scans()
    assert total < 80000
    print("complete output and retention checks passed for", total, "items")
