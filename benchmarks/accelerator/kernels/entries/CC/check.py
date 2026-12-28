"""Small deterministic differential checks, including retained-state invariants."""

from random import Random

import kernel


HUGE = 1 << 211


def _direct(score, post, fields, items, k):
    if fields is None:
        answers = tuple(post(score(x)) for x in items)
    else:
        answers = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return answers
    return tuple(sorted(range(len(items)), key=lambda i: (-answers[i], i))[:k])


def _invariants(engine, cap):
    hot, cold = engine._hot, engine._cold
    assert hot.keys().isdisjoint(cold)
    assert len(hot) + len(cold) <= cap
    assert len(engine._posts) <= cap
    page = engine._page
    if page is None:
        return
    assert len(page.items) <= cap
    assert all(x in hot or x in cold for x in page.items)
    if page.positions is not None:
        for x, ids in page.positions.items():
            assert ids == [i for i, key in enumerate(page.items) if x == key]
            assert (hot.get(x) or cold[x])[1].keys() == {
                name for name in page.watch if x in page.watch[name]
            }
    prefix = page.prefix
    if prefix is not None:
        assert prefix.k <= len(prefix.pool) <= prefix.limit
        order = sorted((-value, i) for i, value in enumerate(prefix.values))
        assert prefix.pool == [pair for pair in order
                               if prefix.fence is None or pair <= prefix.fence]
        assert page.reply == tuple(i for _, i in order[:prefix.k])


def _check(score, post, initial, k, cap, frames):
    private = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, private, k, cap)
    assert private == initial
    if private:
        private[next(iter(private))] += HUGE
    recorded = []
    for items, changes in frames:
        original = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = _direct(score, post, fields, items, k)
        actual = engine.apply(items, changes)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (k, cap, items, changes, actual, expected)
        assert (items, changes) == original
        recorded.append((actual, expected, items, changes, original))
        _invariants(engine, cap)
    for actual, expected, items, changes, original in recorded:
        assert actual == expected and (items, changes) == original
    return sum(len(items) for items, _ in frames)


def _identity(x):
    return x


def _hand():
    sample = (2, 6, 6, -7, 6, 3)
    engine = kernel.make(_identity, _identity, None, 3, 6)
    first = engine.apply(sample, {})
    assert first == (1, 2, 4)
    assert engine.apply((6, -7, 6, 2, 6, 3), {}) == (0, 2, 4)
    assert first == (1, 2, 4)
    count = 12

    def branch(x, read):
        if x < 0:
            return 5
        return read('a' if read('flag') == 0 else 'b')

    small = (1, -1, 1)
    sweep = tuple(range(18))
    frames = [(small, {}), (small, {'flag': 1}), (small, {'a': 99}),
              (sweep, {'b': 4}), (sweep[::-1], {'b': 3}), (small, {}),
              (small, {'flag': 0, 'a': 5}), (sweep, {'a': -5}),
              (small, {'a': 5}), (small, {'a': 4})]
    for k in (None, 2):
        rest = [] if k else [((), {'flag': 1}), (small, {}), ((), {})]
        count += _check(branch, _identity, {'a': 5, 'b': 5, 'flag': 0},
                        k, 5, frames + rest)
    count += _check(lambda x, read: x, _identity, {}, None, 1,
                    [((), {}), ((-HUGE,), {}), ((2, 2), {}), ((-HUGE,), {})])

    # Drain several reserves, cross a tie boundary, then replace most scores.
    keys = tuple(range(52))
    start = {str(i): 100 - i for i in keys}
    frames = [(keys, {}), (keys, {'51': -HUGE}), (keys, {'51': 98}),
              (keys, {'51': 99}), (keys, {'51': -HUGE})]
    frames.extend((keys, {str(i): -100 - i}) for i in range(15))
    frames.append((keys, {str(i): HUGE + i % 4 for i in keys}))
    frames.extend((keys[:i] + (51,) + keys[i + 1:], {}) for i in range(8))
    for k in (1, 3, 52):
        count += _check(lambda x, read: read(str(x)), _identity,
                        start, k, 52, frames)
    # Move tied duplicate positions across both boundaries in the same patch.
    tied = (7, 0, 7, 1, 6, 2, 3, 4, 5) + (8,) * 45
    frames = [(tied, {}), (tied, {'7': 100, '0': -2, '4': 101}),
              (tied, {'7': 90, '6': 101, '4': -1}), (tied, {'8': 102})]
    count += _check(lambda x, read: read(str(x)), _identity, start, 3, 54, frames)

    # Two disjoint scans, many more distinct keys than cache slots.
    engine = kernel.make(_identity, _identity, None, 2, 4)
    assert engine.apply(small, {}) == (0, 2)
    home = engine._page
    for offset in (50, 120):
        assert engine.apply(tuple(range(offset, offset + 62)), {}) == (61, 60)
        assert engine._page is home
        _invariants(engine, 4)
    assert engine.apply(small, {}) == (0, 2)
    count += 2 * (len(small) + 62)
    return count


def _watched(x, read):
    if x % 5 == 0:
        return x
    side = read('gate') % 2
    v = read(str((x + side) % 5))
    if v & 1:
        v += read('gate') + read('gate')
    return x * v + read('bias')


def _post(value):
    if abs(value) > HUGE // 2:
        return -value
    return (value * value % 7) - 4


def _random():
    total = 0
    start = {str(i): i - 2 for i in range(5)}
    start.update(gate=0, bias=1)
    for seed in (80917, 15299):
        rng = Random(seed)
        population = list(range(-9, 12)) + [HUGE, -HUGE, -HUGE + 1]
        for k in (None, 1, 5):
            minimum = k or 0
            page = tuple(rng.choices(population, k=8))
            frames = []
            for step in range(85):
                phase = step % 10
                if phase == 0:
                    page = tuple(rng.choices(population, k=rng.randint(minimum, 14)))
                if phase in (1, 2, 3, 6, 9):
                    items = tuple(list(page))
                elif phase in (4, 5):
                    items = tuple(rng.choices(population, k=23))
                elif phase == 7:
                    items = page[::-1]
                elif phase == 8:
                    items = tuple(rng.choices(population, k=minimum))
                else:
                    items = page
                edits = {}
                if step % 7 == 0:
                    edits = {name: rng.choice(population) for name in start}
                elif phase == 3:
                    edits = frames[-1][1].copy()
                elif step % 4:
                    edits[rng.choice(list(start))] = rng.choice(population)
                frames.append((items, edits))
            plain = [(items, {}) for items, _ in frames]
            for cap in (0, 1, 6, 14, 30):
                total += _check(_watched, _post, start, k, cap, frames)
                total += _check(lambda x: x * x - 3, _post, None, k, cap, plain)
    return total


if __name__ == "__main__":
    total = _hand() + _random()
    assert total < 80000
