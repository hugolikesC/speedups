"""Bounded deterministic checks of frame semantics and internal occupancy."""

from random import Random

import kernel


def verify(actual, expected):
    assert type(actual) is tuple and all(type(v) is int for v in actual)
    assert actual == expected, (actual, expected)


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(i)) for i in items)
    else:
        values = tuple(post(score(i, fields.__getitem__)) for i in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda j: (-values[j], j))[:k])


def inventory(stream, score, post, fields, capacity):
    # Test-only checks. No instrumentation or assumptions about callback counts.
    source = stream._sources
    for store in (source, source.posts):
        assert len(store) <= capacity
        assert store.cold is None or store.cold <= store.keys()
    assert source.links.keys() <= source.keys()
    if stream._last is not None:
        items, answer = stream._last
        assert capacity and len(items) <= capacity and set(items) <= source.keys()
        assert len(answer) <= capacity
    for raw, value in source.posts.items():
        assert value == post(raw)
    if fields is None:
        assert not source.links
        return
    assert not source.trail
    for name, cell in source.fields.items():
        assert cell.value == fields[name] and not cell.marked
        assert (cell.users or set()) == {x for x, path in source.links.items() if cell in path}

    def read(name):
        consulted.add(source.fields[name])
        return fields[name]

    for key, result in source.items():
        consulted = set()
        assert post(score(key, read)) == result
        path = source.links.get(key, ())
        assert len(path) == len(consulted) and set(path) == consulted


def exercise(score, post, initial, k, capacity, frames):
    state = None if initial is None else initial.copy()
    caller = None if initial is None else initial.copy()
    stream = kernel.make(score, post, caller, k, capacity)
    assert caller == initial
    if caller:
        for name in caller:
            caller[name] += 99  # A private copy must already have been made.
    saved = []
    for items, changes in frames:
        snapshot = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        expected = direct(score, post, state, items, k)
        answer = stream.apply(items, changes)
        assert (items, changes) == snapshot
        verify(answer, expected)
        inventory(stream, score, post, state, capacity)
        saved.append((answer, expected))
    for answer, expected in saved:
        verify(answer, expected)
    return tuple(a for a, _ in saved)


def halves(x):
    return x // 2


def choice(x, read):
    if x < 0:
        return -4
    if x == 0:
        return read("east") + read("east")
    return x + read("east" if read("mode") == 0 else "west")


def hand():
    initial = dict(east=4, west=12, mode=0)
    items = (2, -1, 1, 2, 0)
    frames = ((items, {}), (items, {"west": 30}),
              (items, {"mode": 1, "west": -3}), (items, {"east": -4}),
              (items, {"mode": 1}), (items, {"east": -4, "west": -3}))
    first = (3, -2, 2, 3, 4)
    switch = (-1, -2, -1, -1, 4)
    last = (-1, -2, -1, -1, -4)
    assert exercise(choice, halves, initial, None, 5, frames) == (
        first, first, switch, last, last, last)
    assert exercise(choice, halves, initial, 3, 5, frames) == (
        (4, 0, 3), (4, 0, 3), (4, 0, 2), (0, 2, 3), (0, 2, 3), (0, 2, 3))
    exercise(choice, halves, initial, None, 3,
             ((items, {}), ((), {"mode": 1}), ((), {}), ((0,), {}), (items, {})))
    return 12 * len(items) + 2 * len(items) + 1


def plain(x):
    return (x * 3) // 5


def ignores_fields(x, read):
    return x - x % 3


def branch(x, read):
    if x % 9 == 0:
        return x
    group = (x + read("group")) % 3
    value = read(("a", "b", "c")[group])
    if value < 0:
        return x + value * read("bias") + read("group")
    if value == 0:
        return read("bias")
    return x - value


def randomized():
    count = 0
    huge = 1 << 181
    keys = tuple(range(-13, 14)) + (-huge, huge + 1, -(huge + 1), 3 * huge)
    initial = dict(group=0, a=3, b=-5, c=0, bias=-1, unused=3)
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((plain, None), (ignores_fields, {}), (branch, initial)):
            for k in (None, 1, 3, 8):
                for capacity in (0, 1, 12, 43):
                    frames = []
                    for step in range(14):
                        size = rng.randint(k or 0, 42)
                        if step in (0, 7):
                            size = k or 0
                        if step == 8 and k is None:
                            size = 1
                        if step == 10 and k == 3:
                            size = 113
                        items = tuple(rng.choice(keys) for _ in range(size))
                        if step in (3, 4):
                            items = frames[-1][0]
                        if step == 6:
                            items = frames[-1][0][::-1]
                        changes = {}
                        if fields:
                            if step == 1:
                                changes = {"a": 3}
                            elif step in (2, 3, 7, 9):
                                changes = {rng.choice(tuple(fields)): rng.randint(-3, 3)}
                            elif step in (5, 11):
                                changes = {name: rng.choice(keys) for name in fields}
                        frames.append((items, changes))
                        count += len(items)
                    exercise(score, halves, fields, k, capacity, frames)
    return count


def scans():
    # Count initially absent sources without wrapping or modifying the callbacks.
    count = 0
    for cap in (1, 7, 31):
        for width in (max(1, cap - 1), cap, cap + 1, 2 * cap):
            items = tuple(range(width))
            parts = (items[::2], items[1::2])
            stream = kernel.make(plain, halves, None, None, cap)
            for turn in range(cap + 4):
                misses = 0
                for fragment in parts:
                    misses += len(set(fragment).difference(stream._sources))
                    got = stream.apply(fragment, {})
                    verify(got, direct(plain, halves, None, fragment, None))
                    inventory(stream, plain, halves, None, cap)
                    count += len(fragment)
                assert misses == (width if not turn else max(0, width - cap))
    # Populate, displace, change subscribed fields during observation, then revisit.
    a, b = tuple(range(1, 22)), tuple(range(22, 43))
    frames = [(a, {}), (b, {}), (a, {"b": 2}), (b, {"group": 1}),
              (a + b, {"bias": 1}), (a, {"a": -1}), (b, {"c": 2})]
    for step in range(12):
        frames.append((tuple(range(60 + step, 68 + step)), {}))
    for k in (None, 3):
        exercise(branch, halves, dict(group=0, a=2, b=-1, c=3, bias=7),
                 k, 11, frames)
        count += sum(len(keys) for keys, _ in frames)
    return count


if __name__ == "__main__":
    total = hand() + randomized() + scans()
    assert total < 80000, total
