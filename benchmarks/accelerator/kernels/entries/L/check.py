"""Deterministic differential checks for the online batch processor."""

from random import Random

import kernel


def plain(x):
    return (x // 3) * 5 - 17


def watched(x, read):
    if x % 7 == 0:
        return x
    gate = read("switch")
    lane = "left" if (gate + x) % 2 else "right"
    factor = read(lane)
    if factor % 3 == 0:
        factor += read("offset")
    return (x // 2) * factor + read(lane) - read("switch")


def band(raw):
    if abs(raw) >= 2**80:
        return -(raw // 13)
    return (raw // 11) % 9 - 4


def _storage(job, limit):
    """Check retained key sets including dependencies and deferred rows."""
    for stage in (job.source, job.source.following):
        keys = set(stage.table)
        if keys:
            assert not stage.table.pending
            assert all(type(x) is int for x in stage.table.values())
        if stage.deferred is not None:
            inputs, outputs = stage.deferred
            assert not keys and len(inputs) == len(outputs) <= limit
            keys.update(inputs)
        if stage is job.source and job.previous is not None:
            items, scores, reply = job.previous
            assert len(items) == len(scores) <= limit and len(reply) <= limit
            assert set(items) <= keys
        assert len(keys) <= limit
        if stage.reads is not None:
            assert stage.deferred is None
            forward = stage.reads.by_item
            reverse = stage.reads.by_field
            assert set(forward) == keys
            for x, fields in forward.items():
                assert all(x in reverse[f] for f in fields)
            for field, consumers in reverse.items():
                assert all(field in forward[x] for x in consumers)
        if not limit:
            assert stage.reads is None and not stage.hot and not stage.cooldown
            assert stage.deferred is None and job.previous is None and job.pivot is None


def _compare(fn, transform, initial, k, capacity, frames):
    private = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    job = kernel.make(fn, transform, private, k, capacity)
    assert private == fields
    if private is not None:
        private.clear()
    earlier = []
    total = 0
    for t, (items, changes) in enumerate(frames):
        edits = changes.copy()
        original = tuple(list(items))
        if fields is None:
            values = [transform(fn(x)) for x in items]
        else:
            fields.update(changes)
            values = [transform(fn(x, fields.__getitem__)) for x in items]
        if k is None:
            expected = tuple(values)
        else:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        actual = job.apply(items, edits)
        assert items == original and edits == changes
        edits.clear()
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == expected, (t, k, capacity, actual, expected)
        _storage(job, capacity)
        earlier.append((actual, expected))
        total += len(items)
    assert all(reply == reference for reply, reference in earlier)
    return total


def _hand():
    def choose(x, read):
        if x == 0:
            return 10
        selected = read("a") if read("switch") else read("b")
        return selected + x if x > 0 else read("switch") - selected

    def tens(x):
        return x // 10

    initial = {"a": 27, "b": 18, "switch": 0}
    full = kernel.make(choose, tens, initial, None, 5)
    ranked = kernel.make(choose, tens, initial, 3, 5)
    items = (2, 0, 2, 1, -1)
    first = full.apply(items, {})
    assert first == (2, 1, 2, 1, -2)
    assert ranked.apply(items, {}) == (0, 2, 1)
    assert full.apply(items, {"a": 6}) == first
    assert ranked.apply(items, {"a": 6}) == (0, 2, 1)
    assert full.apply(items, {"switch": 1}) == (0, 1, 0, 0, -1)
    assert ranked.apply(items, {"switch": 1}) == (1, 0, 2)
    assert full.apply(items, {"b": 35}) == (0, 1, 0, 0, -1)
    assert ranked.apply(items, {"b": 35}) == (1, 0, 2)
    assert first == (2, 1, 2, 1, -2)

    # A tie at the old cutoff can be much larger than the finalist list.
    # Deleting all of the old leaders must force a fresh selection.
    board = kernel.make(lambda x: x, tens, None, 3, 32)
    assert board.apply((19, 25, 20, 24, 27, 30) + (0,) * 14, {}) == (5, 1, 2)
    assert board.apply((19,) + (20,) * 19, {}) == (1, 2, 3)
    assert board.apply((20,) * 20 + (30,), {}) == (20, 0, 1)
    assert board.apply((-1,) * 19, {}) == (0, 1, 2)
    return 120


def _switches():
    # All source inputs differ, but only four distinct raw values reach post.
    job = kernel.make(lambda x: x % 4, lambda x: -x, None, None, 64)
    batch = tuple(range(37))
    rotated = batch[11:] + batch[:11]
    inserted = rotated[:3] + (301, 302, 301) + rotated[3:]
    batches = (batch, rotated, inserted, tuple(range(400, 480)), tuple(range(500, 580)))
    for i, items in enumerate(batches):
        assert job.apply(items, {}) == tuple(-(x % 4) for x in items)
        _storage(job, 64)
        if i == 0:
            assert job.source.deferred and job.source.following.hot
        if i in (1, 2):
            assert job.source.hot
        if i == 3:
            assert not job.source.hot
        if i == 4:
            assert job.source.deferred
    return sum(map(len, batches))


def _cutoff():
    # A loser may tie the last winner earlier or later, or occur twice.
    fields = {str(x): 0 for x in range(18)}
    fields.update({"2": 12, "4": 10, "6": 7, "8": 7})
    items = tuple(range(18)) + (1, 15)
    smaller = items[:14] + items[15:]
    frames = [(items, {}), (items, {"12": 1}), (items, {"15": 7}),
              (items, {"1": 7}), (items, {"4": -100}), (smaller, {}),
              (smaller, {"14": 50, "16": 1}), (items, {})]
    frames.extend((items, {str(x): x + t for x in range(18)}) for t in range(7))
    return _compare(lambda x, read: read(str(x)), lambda x: x, fields, 3, 32, frames)


def _nearby():
    # Intermittent edits of a branch and its hidden value, with duplicate
    # positions on either side of a moving tie boundary.
    scale = 2**132
    ids = list(range(-13, 14))
    initial = {f"value {i}": i % 5 for i in ids}
    initial.update({f"other {i}": i % 4 for i in ids})

    def lookup(item, read):
        i = item // scale
        value = read(f"value {i}")
        return value if value >= 0 else read(f"other {i}")

    rng = Random(2)
    row = ids + [1, -8, 0, 1]
    frames = []
    for t in range(45):
        if t % 10 == 2:
            row.insert(rng.randrange(len(row)), rng.choice(ids))
        if t % 10 == 4:
            row.pop(rng.randrange(len(row)))
        if t % 10 == 8:
            rng.shuffle(row)
        x = rng.choice(ids)
        edits = {f"value {x}": rng.randrange(-2, 6)}
        if t % 3 == 0:
            edits[f"other {rng.choice(ids)}"] = rng.randrange(6)
        frames.append((tuple(i * scale for i in row), edits))
    return sum(_compare(lookup, lambda v: v // 2, initial, k, limit, frames)
               for k in (None, 3, 7) for limit in (17, 32))


def _frames(seed, k):
    rng = Random(seed)
    floor = 0 if k is None else k
    big = 2**177
    initial = {"left": 6, "right": -1, "switch": 0, "offset": -4, "idle": 10}
    base = list(range(-14, 13)) + [big, -big, big + 17]
    shuffled = base.copy()
    rng.shuffle(shuffled)
    inserted = shuffled[:9] + [base[1], 123456] + shuffled[9:]
    reduced = inserted[:12] + inserted[16:]
    frames = [
        (base, {}), (base, {"left": 6}), (shuffled, {}),
        (inserted, {"idle": -2}), (reduced, {"right": 2}),
        (reduced, {"right": 2}), (reduced, {"switch": 1}),
        (base, {"left": 1, "offset": big}), (base, {"offset": -big}),
        (base[::-1], {"switch": 0, "left": 0}), (base[::-1], {"offset": 9}),
        (base[:floor], {"right": 15, "left": -3, "switch": -3}),
        (base, {}), ([big] * 35, {"switch": 4, "left": 2}),
    ]
    pool = base + [0, 1, -1, 1, 1]
    for j in range(10):
        n = rng.randint(floor, 39)
        if j % 3 == 0:
            items = [rng.randrange(-10000, 10000) for _ in range(n)]
        elif j % 3 == 1:
            items = [rng.choice(pool[:4]) for _ in range(n)]
        else:
            items = [rng.choice(pool) for _ in range(n)]
        fields = rng.sample(list(initial), (j * 5) % 6)
        changes = {f: rng.choice([0, 1, -1, big, rng.randint(-19, 19)]) for f in fields}
        frames.append((items, changes))
    return initial, [(tuple(items), changes) for items, changes in frames]


def main():
    total = _hand() + _switches() + _cutoff() + _nearby()
    for seed in (1, 2):
        for k in (None, 1, 5, 13):
            initial, frames = _frames(seed, k)
            fixed = [(items, {}) for items, _ in frames]
            for limit in (0, 1, 9, 30, 128):
                total += _compare(plain, band, None, k, limit, fixed)
                total += _compare(watched, band, initial, k, limit, frames)
            total += _compare(lambda x, read: x, band, {}, k, 7, fixed)
    assert total < 80000


if __name__ == "__main__":
    main()
