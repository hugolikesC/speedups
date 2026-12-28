"""Exact, bounded checks against fresh evaluation and stable position sorting."""

from random import Random

import kernel


_LARGE = (1 << 173) + 37
_LENGTHS = (0, 12, 12, 12, 35, 3, 65, 65, 5, 0, 10, 26, 1, 97, 35, 20, 12, 50, 7, 7)


def plain(key):
    return (key * key + 5 * key - 13) // (1 + abs(key)) - 23


def watched(key, read):
    branch = key % 6
    if branch == 0:
        return -key
    if branch == 1:
        return key - read("base") + read("base")
    if branch == 2:
        return key + read("bias")
    left = read("switch") % 2
    name = "left" if left else "right"
    value = read(name)
    if value < 0:
        return value * key + read("bias")
    if branch == 3:
        return key + value + read(name)
    return read("base") - value - key


def post(value):
    return (11 - abs(value + 5)) // 4


def direct(score, transform, fields, k, items):
    if fields is None:
        values = tuple(transform(score(key)) for key in items)
    else:
        values = tuple(transform(score(key, fields.__getitem__)) for key in items)
    if k is None:
        return values
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def bounds(stream, capacity, watching):
    if not capacity:
        assert stream.lookup.cache_info().currsize == 0
        assert stream.transform.cache_info().currsize == 0
        return
    memo = stream.answers
    assert len(memo) <= capacity and memo.credit.keys() <= memo.keys()
    assert memo.transform.cache_info().currsize <= capacity
    if stream.previous is not None:
        assert len(stream.previous) <= capacity
        assert set(stream.previous) <= memo.keys()
        assert len(stream.reply) <= capacity
    if watching:
        assert not memo.used
        assert memo.deps.keys() <= memo.keys()
        reverse = {}
        for key, names in memo.deps.items():
            assert len(set(names)) == len(names)
            for name in names:
                reverse.setdefault(name, set()).add(key)
        assert memo.users == reverse


def check_stream(score, transform, initial, k, capacity, frames, saved):
    fields = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = kernel.make(score, transform, initial, k, capacity)
    visits = 0
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = direct(score, transform, fields, k, items)
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected
        assert (items, changes) == before and initial == original
        bounds(stream, capacity, fields is not None)
        saved.append((got, expected))
        visits += len(items)
    return visits


def hand_checks(saved):
    def identity(x):
        return x

    ranked = kernel.make(identity, lambda v: v // 10, None, 4, 2)
    assert ranked.apply((10, 29, 21, -17, 22, 30), {}) == (5, 1, 2, 4)
    tops = kernel.make(identity, identity, None, 3, 8)
    assert tops.apply((7, 3, 7, 5) * 24, {}) == (0, 2, 4)
    assert tops.apply((99,) + (7, 3, 4) * 30, {}) == (0, 1, 4)

    def branch(x, read):
        if x == 0:
            return -100
        active = "right" if read("switch") else "left"
        return read(active) + read(active) + x

    initial = {"left": 3, "right": 3, "switch": 0}
    a = kernel.make(branch, identity, initial, None, 6)
    b = kernel.make(branch, identity, initial, None, 6)
    initial["left"] = 98
    items = (2, 0, 2, 1)
    first = a.apply(items, {})
    assert first == (8, -100, 8, 7)
    # Equal scores after a branch switch still require new dependencies.
    assert a.apply(items, {"switch": 1}) == first
    assert a.apply((), {"right": -2, "left": -1}) == ()
    assert a.apply(items, {"right": -2}) == (-2, -100, -2, -3)
    assert b.apply(items, {}) == first
    assert a.apply(items, {"switch": 0, "left": 1}) == (4, -100, 4, 3)
    bounds(a, 6, True)
    bounds(b, 6, True)
    saved.append((first, (8, -100, 8, 7)))

    # A watched stream with no fields is still a two-argument scorer.
    check_stream(lambda x, read: 5 - x, post, {}, None, 1,
                 (((), {}), ((2, 7), {}), ((1, 1, 1, 1), {})), saved)


def sweeps(saved):
    # Four recurring keys, each separated from its next use by a scan
    # six times larger than the persistent source budget.
    hot = (-11, -15, -23, -71)
    stream = kernel.make(plain, post, None, None, 8)
    assert stream.apply(hot, {}) == tuple(post(plain(k)) for k in hot)
    for j in range(12):
        scan = tuple(range(48 * j, 48 * (j + 1)))
        for items in (scan, hot[::-1] if j % 2 else hot):
            reply = stream.apply(items, {})
            expected = direct(plain, post, None, None, items)
            assert reply == expected
            saved.append((reply, expected))
            bounds(stream, 8, False)
            assert set(hot) <= stream.answers.keys()
    # Each source miss makes exactly one call to the post memo.
    counts = stream.answers.transform.cache_info()
    assert counts.hits + counts.misses == 4 + 12 * 48


def random_frames(rng, initial, k):
    choose = rng.choice
    keys = (-_LARGE, _LARGE, 0, 1, 2, 3, -1, -2, 8, 37, 54)
    fields = {} if initial is None else initial.copy()
    previous = ()
    for step, length in enumerate(_LENGTHS):
        n = max(length, k or 0)
        if step in (2, 3, 7, 19):
            items = previous
        elif step in (4, 13, 17):
            items = tuple(range(step * 100, step * 100 + n))
        else:
            items = tuple(choose(keys) if rng.randrange(4) else rng.randrange(-32, 33)
                          for _ in range(n))
        assert len(items) == n
        previous = items
        changes = {}
        if fields:
            if step in (2, 19):
                changes = fields.copy()
            elif step in (3, 7, 11):
                changes = {"switch": fields["switch"] + 1}
            elif step in (4, 9, 15):
                changes = {name: choose(keys) for name in fields}
            elif step % 3 == 1:
                changes = {choose(tuple(fields)): choose(keys)}
            fields.update(changes)
        yield items, changes


def main():
    saved = []
    hand_checks(saved)
    sweeps(saved)
    initial = {"base": _LARGE, "left": -9, "right": 2, "bias": -3,
               "switch": 1, "unused": 0}
    total = 0
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((plain, None), (watched, initial)):
            for k in (None, 1, 3, 8):
                for cap in (0, 1, 5, 24, 128, 1 << 80):
                    frames = random_frames(rng, fields, k)
                    total += check_stream(score, post, fields, k, cap, frames, saved)
    assert total < 70000
    assert all(got == expected for got, expected in saved)


if __name__ == "__main__":
    main()
