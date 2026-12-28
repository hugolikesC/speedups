"""Small differential checks for the online processor."""

from random import Random

import kernel


BIG = (1 << 257) + 87


def exercise(score, post, fields, k, capacity, frames, manual=None):
    current = None if fields is None else fields.copy()
    initial = None if fields is None else fields.copy()
    proc = kernel.make(score, post, initial, k, capacity)
    assert initial == fields
    if initial:
        # Future reads must observe the processor's private copy.
        initial[next(iter(initial))] += BIG
    initial_after = None if initial is None else initial.copy()
    saved = []
    count = 0
    for i, (items, changes) in enumerate(frames):
        snapshot = tuple(list(items)), changes.copy()
        if current is None:
            values = tuple(post(score(key)) for key in items)
        else:
            current.update(changes)
            values = tuple(post(score(key, current.__getitem__)) for key in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(items)), key=lambda j: (-values[j], j))
            expected = tuple(order[:k])
        if manual is not None:
            assert expected == manual[i]
        reply = proc.apply(items, changes)
        assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert reply == expected, (k, capacity, i, items, changes, reply, expected)
        assert snapshot == (items, changes) and initial == initial_after
        saved.append((reply, expected, items, changes, snapshot))
        count += len(items)
    for reply, expected, items, changes, snapshot in saved:
        assert reply == expected and snapshot == (items, changes)
    return count


def threshold(key, read):
    if key == 4:
        return read("b") if read("switch") else read("a")
    if key == 7:
        return 301
    if key == 2:
        return read("early")
    if key == 8:
        return read("late")
    return 105


def bucket(value):
    return value // 100


def hand():
    fields = dict(switch=0, a=210, b=299, early=120, late=190)
    items = (4, 7, 2, 4, 8, 5)
    # A change of branch is invisible at first. The next edit crosses the
    # boundary. New ties then appear after and before the last winner.
    frames = [(items, change) for change in (
        {}, dict(switch=1), dict(b=300), dict(late=300), dict(early=300),
        dict(switch=0, a=50, b=200, early=-2), dict(a=99, b=BIG),
    )]
    maps = [
        (2, 3, 1, 2, 1, 1), (2, 3, 1, 2, 1, 1), (3, 3, 1, 3, 1, 1),
        (3, 3, 1, 3, 3, 1), (3, 3, 3, 3, 3, 1), (0, 3, -1, 0, 3, 1),
        (0, 3, -1, 0, 3, 1),
    ]
    ranks = [(1, 0, 3)] * 2 + [(0, 1, 3)] * 2 + [(0, 1, 2)] + [(1, 4, 5)] * 2
    count = 0
    for cap in (0, 1, 5, 6, 12):
        count += exercise(threshold, bucket, fields, None, cap, frames, maps)
        count += exercise(threshold, bucket, fields, 3, cap, frames, ranks)
    return count


def hidden_edits():
    fields = dict(switch=0, a=51, b=140, early=120, late=190)
    items = (7, 4, 5, 4, 2, 8)
    frames = [(items, {})]
    frames.extend((items, dict(a=x)) for x in range(52, 106))
    frames.append((items, dict(switch=1)))
    frames.extend((items, dict(b=x)) for x in range(104, 95, -1))
    # Only two of the 64 changes to the raw score affect either reply.
    levels = [0] * 49 + [1] * 12 + [0] * 4
    maps = [(3, level, 1, level, 1, 1) for level in levels]
    ranks = [(0, 1 if level else 2) for level in levels]
    count = exercise(threshold, bucket, fields, None, 6, frames, maps)
    return count + exercise(threshold, bucket, fields, 2, 6, frames, ranks)


def plain(key):
    return key * (key - 17)


def branching(key, read):
    if key % 5 == 0:
        return -key
    route = (read("route") + key) % 3
    value = read(("x", "y", "z")[route])
    if value < 0:
        return read("bias") - key + value + read("bias")
    if value % 4 == 1:
        return read("route") * value + key
    return value + key


def frames_for(rng, fields, k):
    pool = (-BIG, -99, -5, -1, 0, 1, 2, 3, 4, 6, 16, 17, BIG)
    current = fields.copy() if fields else {}
    frames = []
    for i in range(48):
        if i % 12 == 0:
            items = (1,) * (k or 0)
        elif i % 12 == 1:
            items = (1, 1, -BIG, 2, BIG, 0, -1, 3, 0)
        elif i % 12 in (5, 10):
            items = items[::-1]
        elif i % 12 in (7, 11):
            items = tuple(rng.choices(pool, k=rng.randint(k or 0, 21)))
        elif i % 2:
            items = tuple(list(items))
        changes = {}
        if current:
            field = rng.choice(tuple(current))
            kind = i % 9
            if kind == 1:
                changes[field] = current[field]
            elif kind in (2, 3, 5, 7):
                changes[field] = current[field] + rng.choice((-1, 1, 7))
            elif kind == 4:
                changes["route"] = current["route"] + 1
            elif kind == 6:
                changes = {name: rng.choice(pool) for name in current}
            elif kind == 8:
                changes = dict(route=rng.randrange(4), x=rng.randrange(-201, 201))
            current.update(changes)
        frames.append((items, changes))
    return frames


def main():
    total = hand() + hidden_edits()
    fields = dict(route=0, x=-13, y=198, z=57, bias=BIG)
    modes = ((None, plain), ({}, lambda key, read: plain(key)), (fields, branching))
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in modes:
            for k in (None, 1, 4):
                frames = frames_for(rng, initial, k)
                for cap in (0, 1, 5, 9, 21, BIG):
                    total += exercise(score, bucket, initial, k, cap, frames)
    assert total < 80000


if __name__ == "__main__":
    main()
