"""Small direct differentials and capacity checks on synthetic streams."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def verify_cache(engine, capacity, score, post, fields):
    data = engine._data
    assert data.fields == fields and not data.raw
    for cache in (data, data.post):
        assert len(cache) <= capacity
        assert not cache.idle or cache.idle.issubset(cache)
    for raw, transformed in data.post.items():
        assert transformed == post(raw)
    for held in (engine._order, engine._values, engine._answer):
        assert held is None or len(held) <= capacity
    if engine._order is not None:
        assert set(engine._order).issubset(data)
    if not capacity:
        assert engine._order is engine._answer is engine._values is None
    if fields is None:
        assert not data.groups and not data.watch
        return

    # Reconstruct each resident trace from the current values independently.
    union, reverse = set(), {}
    observed = set()

    def read(name):
        observed.add(name)
        return fields[name]

    for signature, members in data.groups.items():
        assert members and union.isdisjoint(members)
        union.update(members)
        for key in members:
            observed.clear()
            assert post(score(key, read)) == data[key]
            assert observed == signature
        for name in signature:
            reverse.setdefault(name, set()).add(signature)
    assert union == data.keys() and reverse == data.watch


def exercise(score, post, initial, k, capacity, frames, static=False):
    fields = None if initial is None else initial.copy()
    supplied = None if fields is None else fields.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == fields
    if supplied:
        supplied.clear()  # An engine must have its own field dictionary.
    saved = []
    count = missing = 0
    for items, changes in frames:
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if static:
            assert not changes
            # With fixed fields, eviction before evaluation excludes requests.
            missing += len(set(items).difference(engine._data))
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        answer = engine.apply(items, changes)
        assert items == old_items and changes == old_changes
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (k, capacity, items, changes, answer, expected)
        verify_cache(engine, capacity, score, post, fields)
        saved.append((answer, expected))
        count += len(items)
    assert all(answer == expected for answer, expected in saved)
    return count, missing, tuple(answer for answer, _ in saved)


def plain(x):
    return x if x % 5 == 0 else (x % 13) - 6


def watched(x, read):
    if x % 7 == 0:
        return x
    if x % 5 == 0:
        return read("base") + read("base") - x
    if (read("route") + x) % 2:
        y = read("left")
        return y if y <= 0 else (x + y) * read("scale")
    y = read("right")
    return y - x if read("route") % 3 else y + read("scale")


def bucket(x):
    return x // 5


def hand():
    def choose(x, read):
        if x < 0:
            return -x
        return x + read("b" if read("route") else "a")

    fields = {"a": 2, "b": 2, "route": 0, "extra": 5}
    items = (3, -5, 3, 4, -7)
    frames = ((items, {}), (items, {"route": 1}), (items, {"a": 100}),
              (items, {"b": -2}), (items, {"extra": 42, "b": -2}))
    count = 0
    for k, first, last in ((None, (2, 2, 2, 3, 3), (0, 2, 0, 1, 3)),
                           (3, (3, 4, 0), (4, 1, 3))):
        for cap in (0, 1, 4, 5, 100):
            n, _, replies = exercise(choose, lambda x: x // 2, fields, k, cap, frames)
            assert replies == (first, first, first, last, last)
            count += n
    for cap in (0, 1, 3):
        n, _, _ = exercise(lambda x, read: x, bucket, {}, None, cap,
                           (((), {}), ((-1,), {}), ((2, 2), {}), ((), {})))
        count += n
    return count


def random_cases():
    count = 0
    huge = 1 << 521
    keys = (-huge, -huge + 7, huge, huge + 1, -2, -1) + tuple(range(-12, 17))
    initial = {"route": 0, "base": 1, "left": 2, "right": huge, "scale": -3, "other": 0}
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((plain, None), (watched, initial)):
            for k in (None, 1, 3, 11):
                frames = []
                for step in range(24):
                    n = rng.randrange(k or 0, 26)
                    if step % 9 == 0:
                        n = k or 0
                    elif step == 1:
                        n = 76
                    items = tuple(rng.choice(keys) for _ in range(n))
                    changes = {}
                    if fields is not None:
                        if step % 6 == 0:
                            changes = {name: rng.choice((-huge, 0, 1, huge, 7)) for name in fields}
                        elif step % 6 in (1, 2):
                            changes = {"route": 1}
                        elif step % 6 == 3:
                            changes = {"left": step - 8, "right": -step}
                        elif step % 6 == 4:
                            changes = {"other": step}
                    if step % 6 == 2:
                        items = frames[-1][0]
                    frames.append((items, changes))
                for cap in (0, 1, 5, 17, 48):
                    count += exercise(score, bucket, fields, k, cap, frames)[0]
    return count


def scans():
    count = 0
    capacity, rounds = 64, 24
    for width in (capacity - 1, capacity + 1):
        for alternating in (False, True):
            frames = []
            for step in range(rounds):
                offset = width if alternating and step % 2 else 0
                order = tuple(offset + (i + step) % width for i in range(width))
                frames.append((order, {}))
            n, misses, _ = exercise(lambda x, read: x + read("bias"), bucket,
                                    {"bias": 1}, 3, capacity, frames, static=True)
            passes = 2 if alternating else 1
            universe = width * passes
            assert misses == universe + (rounds // passes - 1) * max(0, universe - capacity)
            count += n

    # Alternating disjoint sets give way to sustained work in a new region.
    # Some groups have different lifetimes because of changes to their fields.
    frames = []
    for i in range(18):
        base = (i % 2) * 55 if i < 10 else 800
        items = tuple(range(base, base + 58)) + (base, base + 7)
        frames.append((items, {"route": i // 4, "base": i}))
    fields = {"route": 1, "base": 0, "left": 2, "right": 1, "scale": 3}
    count += exercise(watched, bucket, fields, None, capacity, frames)[0]
    return count


def groups():
    names = ("a", "b", "c", "d")
    fields = dict.fromkeys(names + ("base",), 0)

    def grouped(key, read):
        lane = names[key % 4]
        if key % 8 < 4:
            value = read("base") + read(lane)
        else:
            value = read(lane) + read("base")
        return value + key + read(lane)

    engine = kernel.make(grouped, bucket, fields, 6, 64)
    items = tuple(range(64))
    history = []
    for update in ({}, {"a": 6}, {"d": 8, "b": -24}, {"base": 1}, {"base": 1}):
        fields.update(update)
        reply = engine.apply(items, update)
        expected = direct(grouped, bucket, fields, items, 6)
        assert reply == expected
        history.append((reply, expected))
        verify_cache(engine, 64, grouped, bucket, fields)
        assert len(engine._data.groups) == 4
        assert sum(map(len, engine._data.watch.values())) == 8
    assert all(saved == expected for saved, expected in history)
    return len(items) * len(history)


if __name__ == "__main__":
    total = hand() + random_cases() + scans() + groups()
    assert total < 80000
