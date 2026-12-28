"""Bounded differential checks for the online stream implementation."""

from random import Random

import kernel


BIG = (1 << 311) + 17


def watched(x, read):
    if x % 7 == 0:
        return -x
    field = "left" if (read("route") + x) % 2 else "right"
    value = read(field)
    bias = read("bias") if value < 0 else 0
    return (x + value) * (1 + read(field)) - bias


def plain(x):
    return x * (x - 3) if x % 5 else x % 17


def post(x):
    return x // 9 if x % 3 else 0


def direct(score, transform, fields, x):
    raw = score(x) if fields is None else score(x, fields.__getitem__)
    return transform(raw)


def inspect_cache(stream, cap, fields, score, transform):
    assert stream.fields == fields
    for bank in (stream.source, stream.transform):
        assert len(bank.live) <= cap
        assert len(bank.protected) <= (3 * cap) // 4
        assert not bank.protected.keys() & bank.trial.keys()
        assert set(bank.live) == bank.protected.keys() | bank.trial.keys()
        assert 0 <= bank.credit <= 64
        if not cap:
            assert bank.credit == bank.turn == 0
        expected_users = {}
        if bank is stream.source and fields is not None:
            assert bank.paths.keys() == bank.live.keys()
            for key, names in bank.paths.items():
                assert len(names) == len(set(names))
                for name in names:
                    assert name in fields
                    expected_users.setdefault(name, set()).add(key)
        else:
            assert not bank.paths
        assert bank.users == expected_users
    for key, value in stream.source.live.items():
        assert direct(score, transform, fields, key) == value
    for raw, value in stream.transform.live.items():
        assert transform(raw) == value


def run(frames, score, transform, initial, k, cap):
    fields = None if initial is None else initial.copy()
    stream = kernel.make(score, transform, initial, k, cap)
    assert initial == fields
    if initial:
        initial["route"] += 1  # Must leave the stream's private copy unchanged.
    caller = None if initial is None else initial.copy()
    total = 0
    saved = []
    for items, changes in frames:
        old_items, old_changes = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(old_changes)
        values = tuple(direct(score, transform, fields, x) for x in items)
        if k is None:
            expected = values
        else:
            expected = tuple(sorted(range(len(items)),
                                    key=lambda i: (-values[i], i))[:k])
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(i) is int for i in answer)
        assert answer == expected
        assert items == old_items and changes == old_changes and initial == caller
        inspect_cache(stream, cap, fields, score, transform)
        saved.append((answer, expected, items, old_items, changes, old_changes))
        total += len(items)
    for answer, expected, items, old_items, changes, old_changes in saved:
        assert answer == expected and items == old_items and changes == old_changes
    return total


def frames_for(rng, initial, k):
    hot = (-BIG, BIG + 1, -4, 7, 0, 5)
    lengths = (8, 8, 41, 64, 97, 11, 33, 18, 66, 9, 48, 48, 12, 56, 97, 15, 64, 13)
    fields = initial.copy() if initial else {}
    for t, n in enumerate(lengths):
        changes = {}
        if fields:
            if t % 6 == 1:
                changes["left"] = fields["left"]
            elif t % 6 == 2:
                changes["route"] = fields["route"] + 1
            elif t % 6 == 4:
                changes = {name: rng.choice((BIG, -BIG, -1, 0, 3)) for name in fields}
            elif t % 6 == 5:
                changes[rng.choice(tuple(fields))] = rng.randrange(-20, 20)
            fields.update(changes)
        if k is None and t in (2, 10):
            keys = []
        elif t == 0:
            keys = list(hot) + [hot[0], hot[0]]
        elif t == 1:
            keys = list(reversed(hot)) + [hot[0], hot[0]]
        elif t % 4 == 2:
            keys = list(range(1000 * t, 1000 * t + n - 2)) + list(hot[:2])
        elif t % 4 == 3:
            keys = [rng.choice(hot) for _ in range(n)]
        elif t % 4 == 0:
            keys = [rng.randrange(-17, 18) for _ in range(n)]
        else:
            keys = [rng.choice(hot) if rng.randrange(4) else rng.randrange(-80, 80)
                    for _ in range(n)]
        rng.shuffle(keys)
        yield tuple(keys), changes


def hand():
    rank = kernel.make(lambda x: x, lambda v: v // 10, None, 3, 1)
    assert rank.apply((12, 29, 21, 29, -1), {}) == (1, 2, 3)
    assert rank.apply((21, 22, 23), {}) == (0, 1, 2)

    def branch(x, read):
        return x + read("a" if read("route") else "b")

    stream = kernel.make(branch, lambda x: -x, {"a": 3, "b": 7, "route": 1}, None, 4)
    first = stream.apply((2, 1, 2), {})
    assert first == (-5, -4, -5)
    assert stream.apply((), {"a": 3, "b": 9}) == ()
    assert set(stream.source.live) == {1, 2}
    assert stream.apply((), {"route": 0}) == ()
    assert not stream.source.live
    assert stream.apply((1, 2), {}) == (-10, -11)
    assert stream.apply((2, 1), {"b": -4}) == (2, 3)
    assert first == (-5, -4, -5)
    total = 15
    for k in (None, 1, 3):
        total += run([((0, -BIG, 4), {}), ((4, 0, 0), {})],
                     lambda x, read: -x, post, {}, k, 1)
    return total


def feedback():
    # One duplicate in ten crosses the threshold only after substantial reuse.
    cold = kernel.make(plain, post, None, None, 2)
    warm = kernel.make(plain, post, None, None, 2)
    assert warm.apply((-99,) * 8, {}) == (post(plain(-99)),) * 8
    probe = tuple(range(9)) + (8,)
    expected = tuple(post(plain(x)) for x in probe)
    assert cold.apply(probe, {}) == warm.apply(probe, {}) == expected
    assert cold.source.credit == 0 and 8 not in cold.source.protected
    assert warm.source.credit > 0 and 8 in warm.source.protected
    before = warm.source.credit
    sweep = tuple(range(100, 110))
    assert warm.apply(sweep, {}) == tuple(post(plain(x)) for x in sweep)
    assert warm.source.credit < before
    return 8 + 2 * len(probe) + len(sweep)


def sweeps():
    # A first burst earns protection, then every cold sweep spans the cache.
    def evaluate(x):
        return sum((x + i) * (x - 2 * i) for i in range(12))

    hot = (7, -3, BIG, -BIG)
    stream = kernel.make(evaluate, post, None, None, 16)
    burst = tuple(range(30, 50)) + hot * 11
    assert stream.apply(burst, {}) == tuple(post(evaluate(x)) for x in burst)
    assert set(hot) <= stream.source.protected.keys()
    total = len(burst)
    for t in range(9):
        cold = tuple(range(100 + 80 * t, 137 + 80 * t))
        assert stream.apply(cold, {}) == tuple(post(evaluate(x)) for x in cold)
        assert set(hot) <= stream.source.protected.keys()
        total += len(cold)
    credit = stream.source.credit
    assert stream.apply(hot, {}) == tuple(post(evaluate(x)) for x in hot)
    assert stream.source.credit > credit
    total += len(hot)

    # A full sample hit can hide a miss outside the sampled positions.
    mixed = hot * 16
    mixed = mixed[:1] + (22,) + mixed[2:]
    assert stream.apply(mixed, {}) == tuple(post(evaluate(x)) for x in mixed)
    total += len(mixed)

    # Independent reuse after mapping disjoint inputs to common post arguments.
    second = kernel.make(lambda x: x % 5, evaluate, None, None, 8)
    for start in (0, 120, 300):
        keys = tuple(range(start, start + 60))
        assert second.apply(keys, {}) == tuple(evaluate(x % 5) for x in keys)
        total += len(keys)
    assert second.source.credit == 0 and second.transform.credit > 0
    return total


def main():
    total = hand() + feedback() + sweeps()
    for seed in (1, 2):
        rng = Random(seed)
        for cap in (0, 1, 3, 16, 128):
            for k in (None, 1, 5):
                for score in (plain, watched):
                    initial = None if score is plain else {
                        "route": 1, "left": -2, "right": 5, "bias": BIG,
                    }
                    frames = list(frames_for(rng, initial, k))
                    total += run(frames, score, post, initial, k, cap)
    assert total < 80000
    print("Passed", total, "item positions")


if __name__ == "__main__":
    main()
