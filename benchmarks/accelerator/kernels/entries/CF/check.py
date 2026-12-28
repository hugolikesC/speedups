"""Small exact comparisons and cache invariants, with no timing measurements."""

from random import Random

import kernel


def direct(score, post, state, items, k):
    if state is None:
        grades = tuple(post(score(x)) for x in items)
    else:
        def read(field_name):
            return state[field_name]

        grades = tuple(post(score(x, read)) for x in items)
    if k is None:
        return grades
    order = sorted(range(len(items)), key=lambda i: (-grades[i], i))
    return tuple(order[:k])


def inspect_cache(engine, state, capacity):
    assert engine._fields == state
    for cache in (engine._source, engine._second):
        assert len(cache.values) <= capacity
        assert cache.values.keys() == cache.members.keys()
        assert sum(map(len, cache.bands)) == len(cache.members)
        for group in cache.bands:
            assert all(cache.members[x] is group for x in group)
        if cache.trail is not None:
            assert capacity and len(cache.trail) <= 32768
            assert max(cache.trail) <= 8
    source = engine._source.values
    assert engine._dependencies.keys() <= source.keys()
    forward = {(x, f) for x, fields in engine._dependencies.items() for f in fields}
    reverse = {(x, f) for f, keys in engine._users.items() for x in keys}
    assert forward == reverse
    assert all(engine._users.values())
    if engine._last is not None:
        assert 0 < len(engine._last) <= capacity
        assert set(engine._last) <= source.keys()
        assert type(engine._answer) is tuple
    else:
        assert engine._answer is None


def exercise(score, post, initial, k, capacity, frames):
    original = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, original, k, capacity)
    assert original == state
    if original:
        original[next(iter(original))] += 10001  # Exercise the private copy.
    untouched = None if original is None else original.copy()
    snapshots = [(tuple(list(items)), changes.copy()) for items, changes in frames]
    replies = []
    for (items, changes), snapshot in zip(frames, snapshots):
        if state is not None:
            state.update(changes)
        expected = direct(score, post, state, items, k)
        result = engine.apply(items, changes)
        assert (items, changes) == snapshot and original == untouched
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (k, capacity, items, changes, result, expected)
        replies.append((result, expected))
        inspect_cache(engine, state, capacity)
    assert frames == snapshots
    assert all(saved == expected for saved, expected in replies)
    return [saved for saved, _ in replies]


def branch(x, read):
    if x < 0:
        return x
    field = 'left' if read(field_name='switch') == 0 else 'right'
    return x + read(field) + read(field)


def hand():
    items = (1, 0, 1, -1, 2)
    initial = {'left': 3, 'right': -4, 'switch': 0}
    frames = [(items, edits) for edits in
              ({}, {'left': 3}, {'switch': 1}, {'left': 8}, {'right': 4})]
    first = (3, 3, 3, -1, 4)
    second = (-4, -4, -4, -1, -3)
    half = lambda x: x // 2
    for cap in (0, 1, 3, 5, 10**40):
        assert exercise(branch, half, initial, None, cap, frames) == [
            first, first, second, second, (4, 4, 4, -1, 5)]
        assert exercise(branch, half, initial, 3, cap, frames) == [
            (4, 0, 1), (4, 0, 1), (3, 4, 0), (3, 4, 0), (4, 0, 1)]
        ties = [((-1, -2) * 35, {}), ((77, 80, 74), {})]
        assert exercise(lambda x, read: x % 3, lambda x: 0, {}, 3, cap, ties) == [
            (0, 1, 2), (0, 1, 2)]
        exercise(lambda x: x, lambda raw: -raw, None, None, cap,
                 [((-1, -2, -1, -2), {}), ((), {}), ((-2, -1), {})])
    # An empty frame can invalidate a saved nonempty result.
    exercise(branch, half, initial, None, 6,
             [(items, {}), ((), {'switch': 1}), (items, {}), (items, {'left': 3})])


def plain(x):
    return x % 13 - 6 if x & 1 else x * x - x


def watched(x, read):
    if x % 7 == 0:
        return plain(x)
    shift = read('offset')
    field = 'a' if (read('gate') + x) % 3 else 'b'
    v = read(field)
    if v < shift:
        return (x + read('scale') + v) % 9 - read('offset')
    return plain(x) + v - read(field) // 2 + shift


def project(raw):
    return -(1 << 250) + raw // 3 if raw % 4 == 0 else raw % 7 - 5


def random_cases():
    count = 0
    huge = 1 << 223
    start = {'gate': -1, 'offset': 9, 'a': -huge, 'b': 17, 'scale': huge + 3}
    for seed in (428, 901):
        for k in (None, 1, 3, 12):
            rng = Random(seed)
            frames = []
            state = start.copy()
            sizes = (0, 1, 6, 6, 91, 20, 3, 3, 47, 47, 0, 28, 28, 72, 9, 30, 30, 6)
            for j, size in enumerate(sizes):
                if j in (3, 12):
                    items = frames[-1][0]
                elif j in (7, 9, 16):
                    items = frames[-1][0][::-1]
                else:
                    pool = (-huge, huge, -1, -2, 0, 1, 2, 3) + tuple(
                        rng.randrange(-90, 91) for _ in range(size // 2))
                    items = tuple(rng.choice(pool) for _ in range(max(k or 0, size)))
                if j in (0, 2, 6, 11, 14):
                    changes = {}
                elif j in (3, 9, 15):
                    changes = state.copy()
                elif j in (5, 10, 13, 17):
                    changes = {f: state[f] + rng.choice((-huge, 1, huge + 3)) for f in state}
                else:
                    field = 'gate' if j in (1, 4, 12) else rng.choice(tuple(state))
                    changes = {field: state[field] + 1}
                state.update(changes)
                frames.append((items, changes))
            for cap in (0, 1, 4, 32, 256):
                exercise(plain, project, None, k, cap, [(xs, {}) for xs, _ in frames])
                exercise(watched, project, start, k, cap, frames)
                count += 2 * sum(len(xs) for xs, _ in frames)
    assert count == 35840


def cost(x):
    return sum((x + width) ** 2 // width for width in range(1, 18))


def sweeps():
    # All keys within each frame are distinct. Model one miss for each key
    # absent at entry and compare to a serial move-to-most-recent policy.
    hot = (1, 2, 3)
    scans = [tuple(range(base, base + 37)) for base in range(100, 359, 37)]
    engine = kernel.make(cost, abs, None, None, 4)
    recency = {}
    credit_misses = recency_misses = 0
    for items in [hot, hot, *scans, hot]:
        assert len(items) == len(set(items))
        credit_misses += len(set(items) - engine._source.values.keys())
        for x in items:
            if x in recency:
                del recency[x]
            else:
                recency_misses += 1
                if len(recency) == 4:
                    del recency[next(iter(recency))]
            recency[x] = None
        assert engine.apply(items, {}) == tuple(map(cost, items))
        assert set(hot) <= engine._source.values.keys()
        inspect_cache(engine, None, 4)
    assert (credit_misses, recency_misses) == (262, 265)

    # The prior frame's rejected key wins over two fresh candidates.
    one = kernel.make(abs, abs, None, None, 1)
    assert one.apply((1, 2, 3), {}) == (1, 2, 3)
    assert one._source.values == {1: 1}
    assert one.apply((4, 5, 3), {}) == (4, 5, 3)
    assert one._source.values == {3: 3}
    # A promoted key survives seven contests. A duplicate with evidence from
    # a previous contest reaches seven credits and can win a tie on the eighth.
    assert one.apply((3,), {}) == (3,)
    for key in range(20, 27):
        assert one.apply((key, key), {}) == (key, key)
        assert one._source.values == {3: 3}
    assert one.apply((26, 26), {}) == (26, 26)
    assert one._source.values == {26: 26}
    # New sources with the same raw inputs can independently heat the post cache.
    two = kernel.make(lambda x: x % 10, lambda y: -y, None, None, 2)
    for items in ((1, 2), (11, 12), (30, 31, 32, 33, 34, 35)):
        assert two.apply(items, {}) == tuple(-(x % 10) for x in items)
        inspect_cache(two, None, 2)
    assert two._second.values == {1: -1, 2: -2}


if __name__ == "__main__":
    hand()
    random_cases()
    sweeps()
