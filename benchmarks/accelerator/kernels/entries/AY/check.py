"""Small, deterministic comparisons with full recomputation."""

from random import Random

import kernel


def direct(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    order = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(order[:k])


def check_cache(stream, fields, limit):
    keys = set(stream.memo)
    assert len(keys) <= limit
    assert stream.zero.isdisjoint(stream.one)
    assert stream.zero | stream.one <= keys
    assert stream.fields == fields
    assert set(stream.reads) <= keys
    reverse = {}
    for x, names in stream.reads.items():
        for name in names:
            reverse.setdefault(name, set()).add(x)
    assert stream.users == reverse
    if stream.last is not None:
        order, result, _ = stream.last
        assert len(result) <= len(order) <= limit
        assert keys.issuperset(order)
        assert result == direct(stream.score, stream.post, fields, order, stream.k)
    assert tuple(stream.memo.values()) == direct(
        stream.score, stream.post, fields, tuple(stream.memo), None
    )


def run_frames(score, post, initial, k, limit, frames):
    original = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, limit)
    saved = []
    for items, changes in frames:
        before = tuple(list(items)), tuple(changes.items())
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, items, k)
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == expected, (k, limit, items, changes, result, expected)
        assert initial == original
        check_cache(stream, fields, limit)
        saved.append((result, expected, items, changes, before))
    for result, expected, items, changes, before in saved:
        assert result == expected
        assert (items, tuple(changes.items())) == before
    return sum(len(entry[2]) for entry in saved)


def hand_checks():
    def score(x, read):
        if x == 0:
            return 0
        field = "a" if read("switch") == 0 else "b"
        return x + read(field)

    def post(v):
        return v // 2

    initial = {"switch": 0, "a": 4, "b": 8}
    full = kernel.make(score, post, initial, None, 5)
    rank = kernel.make(score, post, initial, 3, 5)
    initial["a"] = 90
    items = (2, 1, 2, 0, -1)
    first = full.apply(items, {})
    assert first == (3, 2, 3, 0, 1)
    assert rank.apply(items, {}) == (0, 2, 1)
    assert full.apply(items, {"b": 10}) == first
    assert full.apply((), {"switch": 1}) == ()
    assert full.apply(items, {"a": -30}) == (6, 5, 6, 0, 4)
    assert full.apply(items, {"b": -10}) == (-4, -5, -4, 0, -6)
    assert rank.apply(items, {"a": -10}) == (3, 0, 2)
    assert first == (3, 2, 3, 0, 1)
    assert initial == {"switch": 0, "a": 90, "b": 8}
    return 6 * len(items)


def plain(x):
    return x * 3 - x % 5


def finish(value):
    return value // 4


def credit_checks():
    hot = tuple(range(8))
    sweep = tuple(range(100, 228))
    frames = [hot, hot, tuple(range(8, 16)), tuple(range(16, 24)),
              hot, sweep, sweep[::-1], hot[::-1]]
    stream = kernel.make(plain, finish, None, None, len(hot))
    for items in frames:
        assert stream.apply(items, {}) == direct(plain, finish, None, items, None)
        assert set(stream.memo) == set(hot)

    one = kernel.make(plain, finish, None, None, 1)
    for x, retained in ((1, 1), (1, 1), (2, 1), (3, 1), (4, 4)):
        assert one.apply((x,), {}) == (finish(plain(x)),)
        assert tuple(one.memo) == (retained,)

    mixed = (10, 11, 12, 9, 9, 9, 9)
    stream = kernel.make(plain, finish, None, 3, 2)
    assert stream.apply(mixed, {}) == direct(plain, finish, None, mixed, 3)
    assert len(stream.memo) == 2 and 9 in stream.memo

    # Every sampled position is new, yet the intervening key occurs 32 times.
    # Refill must eventually allow a full count to discover that key.
    biased = tuple(value for i in range(32) for value in (i, -1))
    stream = kernel.make(plain, finish, None, 2, 16)
    assert stream.apply(sweep, {}) == direct(plain, finish, None, sweep, 2)
    for _ in range(9):
        assert stream.apply(biased, {}) == direct(plain, finish, None, biased, 2)
    assert -1 in stream.memo
    return sum(map(len, frames)) + 5 + len(mixed) + len(sweep) + 9 * len(biased)


def watched(x, read):
    if x % 7 == 0:
        return x
    name = "left" if (read("switch") + x) % 2 else "right"
    offset = read(name)
    if offset % 3:
        offset += read("extra") - read(name)
    return plain(x) + offset + read(name)


def random_frames(rng, k, initial):
    minimum = k or 0
    hot = (0, -1, 2, 1 << 140, 2, -(1 << 195), 9, 0, 11, 30)
    state = None if initial is None else initial.copy()
    for i in range(24):
        mode = i % 8
        if mode == 0:
            items = hot[:minimum]
        elif mode in (1, 2):
            items = hot
        elif mode == 3:
            items = hot[::-1]
        elif mode == 4:
            items = tuple(range(100 * i, 100 * i + rng.randrange(65, 96)))
        elif mode == 5:
            items = (rng.choice(hot),) * rng.randrange(max(minimum, 1), 28)
        else:
            pool = hot + tuple(rng.randrange(-60, 60) for _ in range(10))
            items = tuple(rng.choice(pool) for _ in range(rng.randrange(minimum, 55)))
        changes = {}
        if state:
            if mode == 2:
                changes["switch"] = state["switch"]
            elif mode == 3:
                changes["switch"] = 1 - state["switch"]
            elif mode in (0, 6):
                changes = {name: rng.randrange(-7, 8) for name in state}
                changes["extra"] += 1 << 160
            elif mode == 7:
                changes[rng.choice(tuple(state))] = rng.randrange(-20, 20)
            state.update(changes)
        yield items, changes


def main():
    total = hand_checks() + credit_checks()
    initial = {"switch": 0, "left": -3, "right": 7, "extra": 11}
    for seed in (1, 2):
        for score, fields in ((plain, None), (watched, initial)):
            for k in (None, 1, 3):
                frames = list(random_frames(Random(seed), k, fields))
                for limit in (0, 1, 7, 32, 96):
                    total += run_frames(score, finish, fields, k, limit, frames)

    large = 1 << 2048
    ties = (large, -large, 0) * 56
    for k in (None, 2, len(ties)):
        total += run_frames(lambda x, read: x, lambda v: -large, {}, k, large,
                            [(ties, {}), (ties, {}), (ties[::-1], {})])
    high = (large, -large, large + 1, 0, large + 1) * 32
    total += run_frames(plain, finish, None, 2, 1,
                        [(high, {}), (high[::-1], {})])
    assert 0 < total < 80000


if __name__ == "__main__":
    main()
