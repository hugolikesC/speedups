"""Bounded differential checks for map and position-ranking replies."""

from random import Random

import kernel


def direct(score, post, fields, k, items):
    if fields is None:
        final = tuple(post(score(x)) for x in items)
    else:
        final = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return final
    return tuple(sorted(range(len(items)), key=lambda p: (-final[p], p))[:k])


def exact(actual, expected):
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected


def indexes(obj, capacity):
    assert len(obj.values) <= capacity and len(obj.posted) <= capacity
    if obj.fields is None:
        assert not obj.readers and not obj.support
    else:
        assert obj.support.keys() == obj.values.keys()
        for key, names in obj.support.items():
            assert all(key in obj.readers[name] for name in names)
        for name, keys in obj.readers.items():
            assert all(name in obj.support[key] for key in keys)
    if obj.layout is None:
        assert obj.reply is None and obj.sites is None and obj.levels is None
        assert obj.vector is None
    else:
        assert capacity and len(obj.layout) <= capacity
        assert all(key in obj.values for key in obj.layout)
        if obj.sites is not None:
            sites, levels = {}, {}
            for i, key in enumerate(obj.layout):
                sites.setdefault(key, []).append(i)
                levels.setdefault(obj.values[key], []).append(i)
            assert obj.sites == sites
            if obj.k is not None:
                assert obj.levels == levels
            else:
                assert tuple(obj.vector) == obj.reply


def exercise(score, post, initial, k, cap, frames, retained, hand=None):
    fields = None if initial is None else dict(initial)
    snapshot = None if initial is None else dict(initial)
    stream = kernel.make(score, post, initial, k, cap)
    if initial is not None:
        assert stream.fields is not initial
    size = 0
    for i, (items, changes) in enumerate(frames):
        before = (tuple(list(items)), dict(changes))
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, k, items)
        if hand is not None:
            assert expected == hand[i]
        actual = stream.apply(items, changes)
        exact(actual, expected)
        assert initial == snapshot and before == (items, changes)
        assert stream.fields == fields
        indexes(stream, cap)
        retained.append((actual, expected))
        size += len(items)
    return size


def branch(x, read):
    if x == 7:
        return read("b") if read("switch") else read("a")
    if x == 5:
        return read("other")
    return 0


def hand(retained):
    initial = dict(switch=0, a=0, b=0, other=0)
    items = (7, 20, 7, 5, 7, 20)
    edits = ({}, {"switch": 1, "a": 200, "b": 3}, {"a": -300}, {"b": 4},
             {"other": 8, "b": -4}, {"switch": 0, "a": 8}, {"b": -99})
    frames = tuple((items, patch) for patch in edits)
    tied = (0, 1, 2, 3)
    ranks = (tied, tied, tied, (0, 2, 4, 1), (3, 1, 5, 0),
             (0, 2, 3, 4), (0, 2, 3, 4))
    flat = (0,) * 6
    maps = (flat, flat, flat, (1, 0, 1, 0, 1, 0), (-1, 0, -1, 2, -1, 0),
            (2, 0, 2, 2, 2, 0), (2, 0, 2, 2, 2, 0))
    return sum(exercise(branch, lambda v: v // 4, initial, k, cap, frames,
                        retained, known) for k, known in ((None, maps), (4, ranks))
               for cap in (0, 1, 3, 6, 15))


def plain(x):
    return x * x - 17 * x


def watched(x, read):
    if x % 7 == 0:
        return -x
    if x % 5 == 0:
        return read("scale") * x
    selector = (x + read("route")) % 6
    field = "part" + str(selector)
    v = read(field)
    if v < read("pivot"):
        return x - read(field) * read("scale")
    return v + read("part" + str((selector + 1) % 6))


def randomized(retained):
    size = 0
    fields = dict(route=1, scale=2, pivot=3)
    fields.update(("part" + str(i), i - 2) for i in range(6))
    huge = 2**271 + 73
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, None), (lambda x, read: plain(x), {}),
                               (watched, fields)):
            for k in (None, 1, 7, 19):
                frames = []
                live = dict(initial or {})
                for width in (0, 1, 13, 32, 20):
                    n = max(k or 0, width)
                    pool = (0, -huge, huge, 1, -3, 5, 9, 2, -2, 3, 10, 0, 1)
                    items = tuple(rng.choice(pool) for _ in range(n))
                    for j in range(5):
                        changes = {}
                        if live:
                            if j == 0:
                                changes = {"route": rng.randint(-6, 6)}
                            elif j == 1:
                                changes = {"pivot": live["pivot"]}
                            elif j == 2:
                                changes = {name: rng.randint(-20, 20) for name in live}
                            elif j == 3:
                                changes = {"scale": -huge, "part3": huge}
                            live.update(changes)
                        view = items[::-1] if j == 4 else tuple(list(items))
                        frames.append((view, changes))
                for cap in (0, 1, 5, 24, 64):
                    size += exercise(score, lambda v: v // 7, initial, k, cap,
                                     frames, retained)
    return size


def flat_levels(retained):
    # A large tied group, repeated extreme winners, simultaneous swaps,
    # changes strictly below the cutoff and a return to one level.
    values = [0] * 100 + [1] * 60 + [2] * 24 + list(range(3, 203))
    Random(1).shuffle(values)
    items = tuple(values)
    fields = {str(x): 0 for x in range(203)}
    high = 1 << 420
    edits = ({}, {"0": high}, {"0": high * 2}, {"1": high * 2},
             {"1": -high, "0": 0}, {"2": high, "3": high}, {"3": 0, "2": 0},
             {"1": 0}, {"2": -high, "0": high, "1": high},
             {"2": high, "0": -high}, {"1": 0, "2": 0}, {"0": 0},
             {str(x): x * 16 for x in range(203)}, dict(fields))
    frames = tuple((items, e) for e in edits)
    return sum(exercise(lambda x, read: read(str(x)), lambda v: v // 16, fields,
                        k, len(items), frames, retained)
               for k in (None, 1, 313, len(items)))


def churn(retained):
    rng = Random(2)
    initial = {str(i): 0 for i in range(18)}
    layout = tuple(rng.randrange(18) for _ in range(48))
    frames = []
    for i in range(72):
        # More distinct post inputs than cache slots, but usually only two
        # output values. Switch the same whole group across and within gaps.
        keys = rng.sample(range(18), rng.choice((1, 2, 3, 6, 17)))
        edits = {str(x): rng.choice((0, 1, -1)) * (1000000 + 18*i + x) for x in keys}
        frames.append((layout, edits))
    return sum(exercise(lambda x, read: read(str(x)), lambda v: (v > 0) - (v < 0),
                        initial, k, 48, frames, retained) for k in (11, 45))


def main():
    retained = []
    total = hand(retained) + randomized(retained) + flat_levels(retained)
    total += churn(retained)
    assert total == 76986 and total < 80000
    assert len(retained) == 3270
    for actual, expected in retained:
        exact(actual, expected)


if __name__ == "__main__":
    main()
