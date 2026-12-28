"""Small deterministic checks of values, positions, snapshots and storage."""

from random import Random

import kernel


def _check_storage(obj, capacity):
    assert len(obj.cache) <= capacity
    assert len(obj.posts) == len(obj.fifo) <= capacity
    assert set(obj.fifo) == obj.posts.keys()
    assert obj.stale == {x for x, y in obj.cache.items() if y is None}
    assert obj.pending <= obj.cache.keys()
    if obj.fields is None:
        assert not obj.deps
    else:
        assert obj.deps.keys() == obj.cache.keys()
    subscribers = {}
    for key, reads in obj.deps.items():
        for field in reads:
            subscribers.setdefault(field, set()).add(key)
    assert subscribers == obj.followers
    if obj.prefix is not None:
        prefix = obj.prefix
        assert len(prefix.keys) <= capacity
        assert set(prefix.keys) <= obj.cache.keys()
        if prefix.heads is not None:
            assert len(prefix.heads) <= 2 * len(prefix.sites)
            current = [entry for entry in prefix.heads
                       if prefix.live[prefix.keys[entry[1]]] is entry]
            assert sorted(current) == sorted(
                (-prefix.data[x], group[0]) for x, group in prefix.sites.items())
    if not capacity:
        assert obj.prefix is None


def _run(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    obj = kernel.make(score, post, initial, k, capacity)
    assert initial == original
    if original:
        # Caller owns this dict. A later mutation must not reach the stream.
        original_key = next(iter(original))
        original[original_key] += 1 << 131
        initial[original_key] = original[original_key]
    snapshots = []
    work = 0
    for i, (items, changes) in enumerate(frames):
        keep_changes = changes.copy()
        keep_items = tuple(list(items))
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(items)), key=lambda j: (-values[j], j))
            expected = tuple(order[:k])
        if hand is not None:
            assert expected == hand[i]
        actual = obj.apply(items, changes)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (i, k, capacity, actual, expected)
        assert changes == keep_changes and items == keep_items and initial == original
        _check_storage(obj, capacity)
        snapshots.append((actual, expected, items, keep_items, changes, keep_changes))
        work += len(items)
    for actual, expected, items, keep_items, changes, keep_changes in snapshots:
        assert actual == expected and items == keep_items and changes == keep_changes
    return work


def _small():
    def score(x, read):
        if x == 1:
            return read('right') if read('choose') else read('left')
        if x == 2:
            return read('right')
        return x

    items = (1, 2, 1, 4, 4, 1, 2)
    frames = [(items, {}), (items, {'choose': 1, 'left': 100}),
              (items, {'right': 5}), (items, {'right': 4})]
    mapped = [(3, -2, 3, 2, 2, 3, -2), (-2, -2, -2, 2, 2, -2, -2),
              (2,) * 7, (2,) * 7]
    ranked = [(0, 2, 5, 3), (3, 4, 0, 1), (0, 1, 2, 3), (0, 1, 2, 3)]
    work = 0
    for cap in (0, 1, 3, 6, 7, 8):
        for k, expected in ((None, mapped), (4, ranked)):
            work += _run(score, lambda v: v // 2,
                         {'choose': 0, 'left': 7, 'right': -3}, k, cap, frames, expected)
    # The alternate request can refresh a shared key while the protected
    # reply still needs repair. An unrelated invalid key can also survive.
    seq = [(items, {}), ((2, 1), {'left': 21}), (items, {}),
           ((2,), {'right': 0}), ((1,) * 5, {}), ((1,) * 5, {'right': 11}),
           ((2,), {}), ((1,) * 5, {}), ((), {'choose': 1}), ((1,) * 5, {})]
    return work + _run(score, abs, {'choose': 0, 'left': 4, 'right': 7},
                       None, 9, seq)


def _plain(x):
    return x * 7 - x % 9


def _project(raw):
    return raw // 5


def _no_reads(x, read):
    return _plain(x)


def _watched(x, read):
    if x % 7 == 0:
        return x
    branch = read('mode')
    name = str((x + branch) % 5)
    total = read(name)
    if total % 2:
        total += read(name) + read(str((x + 3) % 5))
    if branch % 3 == 0:
        total -= read('wide')
    return total + x


def _random(rng, fields, k):
    state = fields.copy() if fields else {}
    pool = tuple(range(-7, 9)) + (2**199 + 31, -2**170)
    a = tuple(rng.choices(pool, k=12))
    b = a[::-1]
    frames = []
    for i in range(44):
        if i % 11 < 4:
            items = a
        elif i % 11 < 8:
            items = a if i % 2 else b
        elif k is None and i % 11 == 8:
            items = ()
        else:
            items = tuple(rng.choices(pool, k=rng.randint(k or 0, 21)))
        changes = {}
        if state:
            names = tuple(state)
            if i % 9 == 2:
                changes = {name: rng.randint(-17, 17) for name in names}
            elif i % 7 == 4:
                changes = {'mode': -(1 << 152), 'wide': 1 << 182}
            elif i % 6 == 1:
                changes = state.copy()
            elif i % 4:
                changes = {rng.choice(names): rng.randint(-11, 11)}
            state.update(changes)
        frames.append((items, changes))
    return frames


def _scans():
    def score(x, read):
        return (x + read('delta')) * read('sign') if x else read('hot')

    a = tuple(range(42)) + (0,) * 17 + (17, 2, 41, 3, 8)
    b = a[::-1]
    frames = [(a, {}), (a, {'hot': 98}), (b, {'hot': -700}),
              (a, {'hot': 12}), (a, {'sign': -1, 'delta': -13}),
              (a, {'hot': 90}), (a, {'delta': 9}), (a, {'sign': 1}),
              (a + (-1, 99), {'hot': -500}), (a, {'hot': 0})]
    work = 0
    for cap in (63, 64, 65):
        for k in (None, 1, 9, 63):
            work += _run(score, _project, {'delta': 0, 'sign': 1, 'hot': 9},
                         k, cap, frames)
    return work


def _flips():
    def score(x, read):
        return read(str(x))

    # Repeated edits below the boundary leave obsolete equal-priority
    # entries in the heap. Promote the same group after several reversals.
    items = tuple(range(11)) * 3
    frames = [(items, {}), (items, {'10': 35})]
    for i in range(32):
        changes = {'0': (-1 if i % 2 else -2), '1': -(i % 3)}
        if i % 8 == 7:
            changes['0'] = 20
        if i % 8 == 3:
            changes['10'] = 10 if i % 16 == 3 else 35
        frames.append((items[::-1] if i % 4 == 0 else items, changes))
    return sum(_run(score, lambda v: v, {str(x): x for x in range(11)},
                    k, cap, frames) for k in (None, 4, 11) for cap in (32, 34))


def main():
    total = _small() + _scans() + _flips()
    rng = Random(2)
    initial = {str(i): i - 2 for i in range(5)}
    initial.update(mode=0, wide=-1)
    for score, fields in ((_plain, None), (_no_reads, {}), (_watched, initial)):
        for k in (None, 1, 5, 12):
            for capacity in (0, 1, 5, 11, 12, 13, 1 << 90):
                frames = _random(rng, fields, k)
                data = None if fields is None else fields.copy()
                total += _run(score, _project, data, k, capacity, frames)
    assert total < 80000
    print('Passed full comparisons and storage checks for', total, 'input positions.')


if __name__ == '__main__':
    main()
