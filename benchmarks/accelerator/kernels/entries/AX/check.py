"""Deterministic small checks of ordered values, positional ranks and retention."""

from random import Random

import kernel


def _plain(x):
    return -abs(x - 3)


def _watched(x, read):
    if x % 5 == 0:
        return x
    field = ("a", "b", "c")[(x + read("gate")) % 3]
    value = read(field)
    if value < 0:
        value += read("lower")
    return x + value + read(field)


def _post(v):
    return v // 4


def _retained(stream, capacity):
    keys = set()
    if stream.keys is not None:
        assert len(stream.keys) == len(stream.values) <= capacity
        keys.update(stream.keys)
    else:
        assert stream.values is None and stream.reply is None
    if stream.reply is not None:
        assert len(stream.reply) <= capacity
    bank = stream.bank
    phase = "-"
    if bank is not None:
        phase = "s"
        keys.update(bank)
        if bank.users is not None:
            phase = "d"
            assert bank.active is None
            assert bank.known.issuperset(bank)
            keys.update(bank.known)
            for users in bank.users.values():
                assert users <= bank.known
                keys.update(users)
    assert len(keys) <= capacity
    return phase


def _compare(score, initial, frames, k, capacity, phases=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, _post, supplied, k, capacity)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # The client can reuse its original dictionary.
    saved = []
    trace = []
    total = 0
    for items, changes in frames:
        if fields is None:
            values = tuple(_post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(_post(score(x, lambda name: fields[name])) for x in items)
        expected = values
        if k is not None:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        old_items = tuple(list(items))
        old_changes = changes.copy()
        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (k, capacity, items, changes, actual, expected)
        assert items == old_items and changes == old_changes
        saved.append((actual, expected, items, old_items, changes, old_changes))
        trace.append(_retained(stream, capacity))
        total += len(items)
    for answer, expected, items, previous, changes, original in saved:
        assert answer == expected and items == previous and changes == original
    if phases is not None:
        assert "".join(trace) == phases, trace
    return total


def _random_frames(rng, initial, k, huge):
    fields = {} if initial is None else initial.copy()
    pool = tuple(range(-12, 13)) + (huge, -huge, huge + 1, -1, -2, 0)
    frames = []
    for i in range(18):
        step = i % 9
        if step == 0:
            base = tuple(rng.choices(pool, k=rng.randrange(38, 54)))
            items = base
        elif step == 1:
            items = tuple(rng.sample(base, len(base)))
        elif step in (2, 3):
            items = frames[-1][0]
        elif step == 4:
            items = tuple(rng.choices(pool, k=rng.randrange(k or 0, 45)))
        elif step == 5:
            items = tuple(x + huge * 7 for x in base)
        elif step == 6:
            items = base[::-1]
        elif step == 7:
            items = (rng.choice(pool),) * (k or 0)
        else:
            items = tuple(rng.choices(pool, k=rng.randrange(k or 0, 32)))
        changes = {}
        if fields:
            if step == 2:
                changes = {"gate": fields["gate"]}
            elif step in (3, 7):
                changes = {"gate": fields["gate"] + 1}
            elif step == 5:
                changes = {f: rng.choice(pool) for f in fields}
            elif step in (4, 8):
                changes = {rng.choice(tuple(fields)): rng.choice(pool)}
            fields.update(changes)
        frames.append((items, changes))
    return frames


def main():
    keys = (-2, 7, 7, 8, 0)
    for k, expected in ((None, (-1, 3, 3, 4, 0)), (3, (3, 1, 2))):
        stream = kernel.make(lambda x: x, lambda v: v // 2, None, k, 5)
        assert stream.apply(keys, {}) == expected
    watch = lambda x, read: x + read("a" if read("switch") else "b")
    stream = kernel.make(watch, lambda v: v // 2, {"switch": 1, "a": 4, "b": -2}, None, 4)
    saved = stream.apply((0, 1, 3, 6), {})
    assert stream.apply((0, 1, 3, 6), {"switch": 0}) == (-1, -1, 0, 2)
    assert saved == (2, 2, 3, 5)
    total = 18

    huge = (1 << 179) + 23
    initial = {"gate": 0, "a": 3, "b": -2, "c": 0, "lower": -5, "quiet": 0}
    a = tuple(range(8))
    b = a[::-1]
    d = tuple(range(120, 128))
    frames = [
        (a, {}), (a, {}), (b, {}), (b, {"gate": 1}), (b, {"quiet": -7}),
        (d, {"gate": 2}), (d, {"gate": 1}), (b, {}),
        (d, {"gate": 2}), (a, {"a": -9}), (b, {}),
        (d, {}), (d, {}), (d, {}), (d[::-1], {}), (d, {}), (d[::-1], {}),
    ]
    for k in (None, 1, 3, 8):
        total += _compare(_watched, initial, frames, k, 8, "--s" + "d" * 10 + "---s")
        overflow = frames[:5] + [
            (b + d, {"b": huge}), (a, {"gate": -huge}), (b, {"c": -huge}),
            (b, {"lower": huge}), (b + a, {"a": -1}), (a, {"a": 2}),
        ]
        total += _compare(_watched, initial, overflow, k, 8)
        ties = [((-1,) * 105, {}), ((-2, -1, 0) * 35, {}), ((7, 9) * 54, {})]
        total += _compare(lambda x, read: x, {}, ties, k, 120)
    total += _compare(_watched, initial, frames[:5] + [
        ((), {"a": huge}), ((), {"gate": -3}), (b, {}), ((), {}), (a, {"a": -1})
    ], None, 8)
    for seed in (1, 2):
        rng = Random(seed)
        for score, start in ((_plain, None), (_watched, initial)):
            for k in (None, 1, 3, 15):
                batch = _random_frames(rng, start, k, huge)
                for cap in (0, 1, 12, 51, huge):
                    total += _compare(score, start, batch, k, cap)
    assert total < 80_000
    return total


if __name__ == "__main__":
    main()
