"""Bounded differential checks for the online kernel."""

from random import Random

import kernel


_BIG = (1 << 149) + 37


def simple(x):
    return x * 3 - 4


def watched(x, read):
    if x % 7 == 0:
        return x
    branch = "left" if (x + read("route")) % 2 else "right"
    base = read(branch)
    if base % 2:
        return x + read(branch) + read("bias")
    return base - x


def quantize(value):
    return value // 11


def settings():
    return {"route": 0, "left": 3, "right": -4, "bias": 6, "unused": 0}


def direct(items, score, post, fields, k):
    if fields is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, fields.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(items)), key=lambda j: (-values[j], j))[:k])


def bounded(engine, capacity):
    # Check the retained-key union, including old conditional read edges.
    keys = set(engine._keys)
    assert len(engine._keys) == len(engine._values) <= capacity
    assert len(engine._leaders) <= capacity
    if capacity:
        memo = engine._memo
        assert keys.issubset(memo) or (not memo and memo.fields is None)
        keys.update(memo)
        keys.update(memo.seen)
        for group in memo.users.values():
            keys.update(group)
        assert memo.finish.cache_info().currsize <= capacity
    else:
        assert engine._memo is None
    assert len(keys) <= capacity


def exercise(frames, score, post, initial, k, capacity):
    source = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    engine = kernel.make(score, post, source, k, capacity)
    assert source == state
    if source is not None:
        source.clear()  # The caller owns this dictionary.
    saved = []
    total = 0
    for keys, delta in frames:
        original = tuple(list(keys))
        changes = dict(delta)
        total += len(keys)
        assert k is None or 1 <= k <= len(keys)
        if state is not None:
            state.update(delta)
        expected = direct(keys, score, post, state, k)
        answer = engine.apply(keys, changes)
        assert keys == original and changes == delta
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == expected, (k, capacity, keys, delta, answer, expected)
        bounded(engine, capacity)
        saved.append((answer, expected, keys, original, changes, delta.copy()))
    for answer, expected, keys, original, changes, delta in saved:
        assert answer == expected and keys == original and changes == delta
    return total


def hand():
    items = (3, 2, -1, 3, 4)
    score = lambda x: x * 2
    post = lambda v: v // 4
    plain = kernel.make(score, post, None, None, 5)
    rank = kernel.make(score, post, None, 3, 5)
    first = plain.apply(items, {})
    assert first == (1, 1, -1, 1, 2)
    assert rank.apply(items, {}) == (4, 0, 1)
    assert plain.apply((), {}) == ()
    assert first == (1, 1, -1, 1, 2)

    choose = lambda x, get: get("left") if get("route") == x else get("right")
    stream = kernel.make(choose, post, settings(), 2, 2)
    assert stream.apply((0, 1, 0), {}) == (0, 2)
    assert stream.apply((0, 1, 0), {"route": 1}) == (1, 0)
    assert stream.apply((0, 1, 0), {"left": -12, "right": 5}) == (0, 2)
    return 19


def random_frames(rng, k, observing):
    fields = settings()
    prior = ()
    for turn in range(20):
        low = k or 0
        n = rng.randrange(max(low, 8), 59)
        if turn in (0, 13) and k is None:
            items = ()
        elif turn in (2, 6, 10, 16) and prior:
            items = prior
        elif turn in (3, 9, 15) and prior:
            permutation = list(prior)
            rng.shuffle(permutation)
            items = tuple(permutation)
        elif turn in (4, 14):
            items = (rng.choice((-_BIG, _BIG, 0, 3)),) * n
        elif turn in (7, 18):
            base = tuple(rng.randrange(-4, 5) for _ in range(rng.randint(2, 7)))
            items = (base * (1 + n // len(base)))[:n]
        elif turn % 2:
            items = tuple(rng.randrange(-12, 13) for _ in range(n))
        else:
            items = tuple(rng.randrange(-_BIG, _BIG) for _ in range(n))
        delta = {}
        if observing:
            if turn % 6 == 0:
                delta = {name: rng.choice((-_BIG, 0, 7, _BIG)) for name in fields}
            elif turn % 6 == 1:
                delta = {"route": fields["route"]}
            elif turn % 6 == 2:
                delta = {"route": 1 - fields["route"]}
            elif turn % 6 == 3:
                delta = {"unused": turn}
            elif turn % 6 == 4:
                delta = {rng.choice(("bias", "left", "right")): rng.randrange(-10, 10)}
            fields.update(delta)
        yield items, delta
        prior = items


def slices():
    original = tuple(range(100, 228))
    row = original
    yield row, {}
    yield row, {}
    for move in (7, 4, 9, 1):
        row = row[move:] + tuple(range(row[-1] + 1, row[-1] + 1 + move))
        yield row, {}
    yield original, {}
    yield original[50:98], {}
    yield original[50:98] + (_BIG, _BIG), {}
    yield original, {}
    yield original[2:] + original[:2], {}
    yield original, {}
    row = original[:71] + (2000, -_BIG, 2000) + original[71:]
    yield row, {}
    yield row[:10] + row[15:], {}
    yield row[:30] + (1, 2) + row[36:], {}
    yield original, {}
    # Drop all old leaders, then restore them.
    yield original[:90] + (-1,) * 38, {}
    yield original, {}
    yield tuple(reversed(original)), {}


def main():
    count = hand()
    for seed in (1, 2):
        rng = Random(seed)
        for initial, score in ((None, simple), (settings(), watched)):
            for k in (None, 1, 5):
                for capacity in (0, 1, 7, 48, 128):
                    count += exercise(random_frames(rng, k, initial is not None),
                                      score, quantize, initial, k, capacity)

    for k in (None, 7, 44):
        count += exercise(slices(), simple, quantize, None, k, 140)
    count += exercise(slices(), watched, quantize, settings(), 7, 128)
    count += exercise(slices(), lambda x, read: simple(x), quantize, {}, 3, 80)

    def sparse(x, read):
        return read("bias") if x == 37 else x

    board = tuple(range(96))
    frames = [(board, {"bias": v}) for v in (1, 2, 150, 149, 3, -_BIG, _BIG)]
    count += exercise(frames, sparse, quantize, settings(), 6, 96)

    blocks = ((22,), (8, 9, -5, 8), (1, 1, 2, 7, 5), (3, 2, 3, 2, 1, 3))
    for k in (None, 1, 8, 41):
        for cap in (0, 1, 6):
            frames = [((block * 41)[:41], {}) for block in blocks]
            frames += [(items[:-1] + (_BIG,), {}) for items, _ in frames]
            count += exercise(frames, simple, quantize, None, k, cap)
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
