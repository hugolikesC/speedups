"""Bounded differential tests for the stream processor."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(item)) for item in items)
    else:
        values = tuple(post(score(item, fields.__getitem__)) for item in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda j: (-values[j], j))[:k])


def limits(engine, capacity):
    memo = engine.memo
    assert not memo.pending
    assert len(memo) <= capacity and len(memo.posts) <= capacity
    assert len(engine.rank.order) <= capacity and len(engine.rank.edits) <= capacity
    if engine.items is not None:
        assert len(engine.items) == len(engine.values) <= capacity
        assert len(engine.reply) <= capacity
        assert set(engine.items).issubset(memo)
    if memo.fields is not None and capacity:
        assert memo.reads.keys() == memo.keys()
        for field, subscribers in memo.users.items():
            assert all(field in memo.reads[x] for x in subscribers)
        for x, fields in memo.reads.items():
            assert all(x in memo.users[f] for f in fields)
    if not capacity:
        assert engine.items is engine.values is engine.reply is None
        assert not memo.reads and not memo.users


def compare(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    source = None if initial is None else initial.copy()
    engine = kernel.make(score, post, source, k, capacity)
    assert source == initial
    if source:
        # A caller can edit its own copy before any frame is evaluated.
        for f in source:
            source[f] += 700
    original = None if source is None else source.copy()
    saved = []
    count = 0
    for items, changes in frames:
        before = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        actual = engine.apply(items, changes)
        assert source == original and changes == before
        assert type(actual) is tuple and all(type(i) is int for i in actual)
        assert actual == expected, (capacity, k, items, changes, actual, expected)
        limits(engine, capacity)
        saved.append((actual, expected))
        count += len(items)
    for reply, expected in saved:
        assert reply == expected
    return count


def hand_check():
    def value(x, read):
        return x + read("odd" if x % 2 else "even")

    items = (4, 1, 4, -3)
    fields = {"odd": 2, "even": -2}
    for capacity in (0, 1, 4):
        full = kernel.make(value, lambda x: x // 2, fields, None, capacity)
        rank = kernel.make(value, lambda x: x // 2, fields, 3, capacity)
        old = full.apply(items, {})
        assert old == (1, 1, 1, -1)
        assert rank.apply(items, {}) == (0, 1, 2)
        assert rank.apply(items, {"odd": 7}) == (1, 3, 0)
        assert full.apply(items, {"odd": 7}) == (1, 4, 1, 2)
        assert full.apply((), {"even": 0}) == ()
        assert full.apply(items, {}) == (2, 4, 2, 2)
        assert old == (1, 1, 1, -1)
    return 60


def watched(x, read):
    kind = x % 5
    if not kind:
        return x
    if kind == 1:
        return x - read("a") - read("a")
    if kind == 2:
        return x * read("b") + read("d")
    choice = read("mode")
    if choice < 0:
        return x + read("c")
    if read("a") % 2:
        return x * read("d")
    return read("b") - x


def plain(x):
    return x * 7 - 11


def fold(x):
    return (x // 4) % 23 - 14


def samples(seed, watched_mode, k):
    rng = Random(seed)
    big = 1 << 211
    choices = (-big, big + 3, 0, 1, -3, 6, -12)
    minimum = k or 0

    def fresh(n):
        return tuple(rng.choice(choices) if rng.randrange(4) == 0 else
                     rng.randrange(-130, 150) for _ in range(n))

    for _ in range(3):
        items = fresh(64)
        yield items, {}
    for _ in range(3):
        batch = list(items)
        for j in range(rng.randrange(1, 4)):
            batch[rng.randrange(len(batch))] = rng.choice(choices)
        items = tuple(batch)
        yield items, {}
    items = items[2:] + fresh(2)
    yield items, {}
    items = fresh(3) + items[:-3]
    yield items, {}
    items = items[1:-2]
    yield items, {}
    items += fresh(3)
    yield items, {}
    yield items, {"mode": 0} if watched_mode else {}
    yield items, {"mode": -1} if watched_mode else {}
    yield items, {"c": big, "a": -big} if watched_mode else {}
    yield items, {}
    yield items[::-1], {}
    repeated = (big, big, -big, 2, -3) * 14 + (big, big)
    yield repeated, {}
    yield repeated, {"a": 11, "mode": 1, "b": -1, "d": 9} if watched_mode else {}
    yield (big,) * 104, {}
    yield fresh(minimum), {"mode": 0} if watched_mode else {}
    yield fresh(max(minimum, 1)), {}
    for i in range(5):
        updates = {}
        if watched_mode:
            for field in ("a", "b", "c", "d", "mode"):
                if rng.randrange(3) == 0:
                    updates[field] = rng.choice(choices)
        yield fresh(rng.randrange(minimum, 105)), updates


def shifts():
    items = tuple(range(128))
    yield items, {}
    for changes in ({"mode": 1}, {"b": -6}, {"a": 30}, {"mode": 0}, {"b": 80}):
        yield items, changes
    for i in range(48):
        if i % 4 == 0:
            items = items[3:] + (201 + i, -i, 7)
        elif i % 4 == 1:
            items = (400 - i,) + items[:-1]
        elif i % 4 == 2:
            items = items[:-4]
        else:
            items = items + (7, 70, 71, i)
        yield items, {"b": -i} if i % 3 == 0 else {}
    for _ in range(4):
        yield items, {}


def run():
    total = hand_check()
    fields = {"mode": 0, "a": 6, "b": -5, "c": 23, "d": 4}
    for seed in (1, 2):
        for capacity in (0, 1, 17, 96):
            for k in (None, 1, 7, 29):
                watch = (seed == 2)
                frames = samples(seed + capacity + (k or 0), watch, k)
                total += compare(watched if watch else plain, fold,
                                 fields if watch else None, k, capacity, frames)

    def local(x, read):
        return read("a" if read("mode") else "b") if x == 7 else x

    for k in (None, 8, 88):
        total += compare(local, fold, fields, k, 128, shifts())

    # Displace keys from a full cache. Include a duplicated source, an
    # invalidation of both occurrences, and a later ranking change.
    ids = tuple(range(64))
    shared = (7,) + ids[1:]
    changes = [
        (ids, {}), ((81,) + ids[1:], {}), (shared, {}),
        (shared, {"b": 100}), (shared[:-1] + (300,), {}),
        (ids[1:] + (42,), {"b": 0}), (ids, {"b": -9}),
    ]
    total += compare(local, lambda x: x, fields, 6, 64, changes)

    for cap in (0, 1, 200):
        for k in (None, 80):
            patterns = [((2, -1, 2, 6, 7) * 16, {}),
                        ((2, 2, 3) * 26 + (2, 2), {}),
                        ((1,) * 80, {}), ((2, -1) * 40, {})]
            total += compare(lambda x, read: x, lambda x: x, {}, k, cap, patterns)
    assert total < 80000
    return total


if __name__ == "__main__":
    run()
