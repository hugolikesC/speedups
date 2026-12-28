"""Online differential tests and independent inspection of retained edges."""

from itertools import product
from random import Random

import kernel


def exact(answer, expected):
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected, (answer, expected)


def resident_check(engine, state, score, post, items, k, capacity):
    cache = engine.cache
    assert len(cache) <= capacity and len(cache.after) <= capacity
    assert all(post(x) == v for x, v in cache.after.items())
    if engine.items is None:
        assert engine.reply is None and engine.cut is None
    else:
        assert capacity and engine.items == items and len(items) <= capacity
        assert len(engine.reply) <= capacity
        if k:
            assert engine.cut == cache[items[engine.reply[-1]]]
    if state is None:
        assert all(post(score(key)) == value for key, value in cache.items())
        return

    # Recreate each resident's read sequence independently. Both directions
    # must be exact, including after a reroute with equal final values.
    watch = cache.fields
    assert watch.data == state
    assert watch.current is None and watch.last is None
    assert watch.heads.keys() <= cache.keys()
    assert cache.keys() <= set(items)
    count = 0
    for key, value in cache.items():
        reads = {}

        def read(name):
            reads[name] = None
            return state[name]

        assert post(score(key, read)) == value
        link = watch.heads.get(key)
        for name in reversed(reads):
            assert link == name
            link = watch.index[name][1][key]
        assert link is None
        count += len(reads)
    assert count == sum(len(record[1]) for record in watch.index.values())


def run(score, post, initial, frames, k, capacity, saved, expected=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied is not None:
        supplied.clear()  # This caller no longer owns the stream's field values.
    total = 0
    for t, (items, changes) in enumerate(frames):
        before = changes.copy()
        ordered = tuple(list(items))
        if fields is None:
            values = tuple(post(score(key)) for key in items)
        else:
            fields.update(changes)
            values = tuple(post(score(key, fields.__getitem__)) for key in items)
        wanted = values if k is None else tuple(
            sorted(range(len(items)), key=lambda j: (-values[j], j))[:k])
        if expected is not None:
            exact(wanted, expected[t])
        answer = engine.apply(items, changes)
        assert items == ordered and changes == before
        exact(answer, wanted)
        resident_check(engine, fields, score, post, items, k, capacity)
        saved.append((answer, wanted))
        total += len(items)
    return total


def hand(saved):
    def score(x, read):
        if x < 0:
            return x
        if x == 0:
            field = "left" if read("selector") == 0 else "right"
            return read(field) + read(field)
        return read("base") + x

    state = {"selector": 0, "left": 5, "right": 6, "base": 10, "unused": 0}
    items = (0, 1, 0, 7, -2)
    frames = (
        (items, {}),
        (items, {"selector": 1, "unused": -900}),
        (items, {"left": 50, "base": 10}),
        (items, {"right": 10}),
        (items, {"base": 20}),
        ((7, 0, 1, 7), {"selector": 0, "left": 1}),
    )
    answers = ((2, 2, 2, 3, -1),) * 3 + (
        (4, 2, 4, 3, -1), (4, 4, 4, 5, -1), (5, 0, 4, 5))
    winners = ((3, 0, 1),) * 3 + ((0, 2, 3), (3, 0, 1), (0, 3, 2))
    total = 0
    for capacity in (0, 1, 3, 5, 50):
        for k, expected in ((None, answers), (3, winners)):
            total += run(score, lambda v: v // 5, state, frames, k, capacity, saved, expected)
    return total


def rankings(saved):
    # The first two winners exchange order, then tie, with repeated positions.
    state = {"a": 10, "b": 12, "c": 6, "d": 0}
    items = (0, 1, 2, 0, 3, 3)
    edits = ({}, {"a": 13}, {"b": 13}, {"d": 4}, {"d": 6}, {"c": -1}, {"a": -2})
    frames = tuple((items, changes) for changes in edits)
    expected = ((1, 0, 3, 2), (0, 3, 1, 2), (0, 1, 3, 2), (0, 1, 3, 2),
                (0, 1, 3, 2), (0, 1, 3, 4), (1, 4, 5, 2))
    lookup = lambda key, read: read("abcd"[key])
    identity = lambda v: v
    total = run(lookup, identity, state, frames, 4, 6, saved, expected)
    # Complete ternary tie patterns across both sides of a moving cutoff.
    table = tuple((items, dict(zip("abcd", row))) for row in product((-1, 0, 1), repeat=4))
    for k in range(1, len(items) + 1):
        total += run(lookup, identity, state, table, k, len(items), saved)
    return total


def dynamic(key, read):
    if key % 7 == 0:
        return key
    tag = "route" + str(key % 3)
    if key % 2:
        mode, switch = read(tag), read("switch")
    else:
        switch, mode = read("switch"), read(tag)
    if switch % 3 == 0:
        return mode - key
    lane = "line" + str((mode + key) % 5)
    value = read(lane) + read(tag) + read(lane)
    if value % 2:
        value += read("adjust")
    return value + key % 11


def plain(key):
    return key * (key % 9) - key // 4


def random_checks(seed, saved):
    rng = Random(seed)
    big = 1 << 300
    keys = tuple(range(-19, 23)) + (-big, big, big + 1, -big + 1)
    names = ("switch", "adjust", "route0", "route1", "route2",
             "line0", "line1", "line2", "line3", "line4", "unused", "offline")
    initial = {name: i - 5 for i, name in enumerate(names)}
    sizes = (0, 1, 8, 48, 48, 48, 48, 48, 48, 48, 48, 16, 16, 16, 75, 75, 75, 75, 6, 0)
    total = 0
    for fn, fields in ((plain, None), (dynamic, initial)):
        for k in (None, 1, 3, 8):
            frames = []
            items = ()
            state = dict(initial)
            for t, size in enumerate(sizes):
                n = max(size, k or 0)
                if n != len(items) or t == 8:
                    items = tuple(rng.choice(keys) for _ in range(n))
                elif t in (9, 16):
                    items = items[::-1]
                else:
                    items = tuple(list(items))
                if fields is None or t % 6 == 0:
                    changes = {}
                elif t % 6 == 1:
                    changes = {"unused": big + t, "switch": state["switch"]}
                elif t % 6 == 2:
                    changes = {rng.choice(names): rng.randrange(-10, 11)}
                elif t % 6 == 3:
                    changes = {"route1": -big + t, "adjust": big + 2}
                elif t % 6 == 4:
                    changes = {name: rng.choice(keys) for name in names}
                else:
                    changes = {"switch": state["switch"] + 1}
                state.update(changes)
                frames.append((items, changes))
            for capacity in (0, 1, 9, 96):
                total += run(fn, lambda v: v // 7, fields, frames, k, capacity, saved)
    empty = (((), {}), ((big, -big, big), {}), ((), {}), ((big,), {}))
    total += run(lambda x, read: -x, lambda v: v, {}, empty, None, 1, saved)
    return total


def main():
    saved = []
    count = hand(saved) + rankings(saved)
    for seed in (1, 2):
        count += random_checks(seed, saved)
    assert count == 51624 and len(saved) == 1841
    for answer, expected in saved:
        exact(answer, expected)


if __name__ == "__main__":
    main()
