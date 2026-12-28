"""Direct differential, snapshot and representation checks for the batch map."""

from itertools import product
from random import Random

import kernel


BIG = (1 << 193) + 17
FIELDS = {"gate": 0, "base": -2, "rate": 5, "fee": 9, "δ": 3, "unused": 0}


def plain(x):
    return x * (x - 3)


def watched(x, read):
    if x % 7 == 0:
        return x // 7
    if x & 1:
        base, gate = read("base"), read("gate")
    else:
        gate, base = read("gate"), read("base")
    if (gate + x // 2) % 3 == 0:
        rate = read("rate")
        if rate < 0:
            rate += read("δ")
    else:
        rate = read("fee")
    return (x + base) * rate - read("base") // 8


def post(y):
    return y % 7 - 3 if y % 5 else -(y // 5)


def audit(stream):
    assert len(stream.posts) <= stream.capacity
    assert len(stream.owner) + int(stream.probe is not None) <= stream.capacity
    assert all(x in stream.owner for x in stream)
    assert stream.frequency is stream.preferred is None
    assert not stream.victims and not stream.log
    assert stream.last is None or stream.last in stream.groups.values()
    assert sum(len(g.answers) for g in stream.groups.values()) == len(stream.owner)
    expected_index = {}
    for sig, group in stream.groups.items():
        assert group.answers and group.reads == dict(sig)
        for name in group.reads:
            expected_index.setdefault(name, set()).add(group)
        assert all(stream.owner[x] is group for x in group.answers)
        if group.epoch is stream.epoch:
            assert group.valid == all(stream.fields[f] == v for f, v in sig)
    assert stream.by_name == expected_index
    if not stream.stale:
        for x, answer in stream.items():
            group = stream.owner[x]
            assert group.epoch is stream.epoch and group.valid
            assert group.answers[x] == answer


def verify(score, initial, k, capacity, frames):
    supplied = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied:
        supplied["base"] = BIG  # the stream must own its initial state
    snapshot = None if supplied is None else supplied.copy()
    saved = []
    for items, changes in frames:
        keys, edits = list(items), changes.copy()
        if state is None:
            values = tuple(post(score(x)) for x in keys)
        else:
            state.update(edits)
            values = tuple(post(score(x, state.__getitem__)) for x in keys)
        expected = values if k is None else tuple(
            sorted(range(len(keys)), key=lambda i: (-values[i], i))[:k]
        )
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == expected and stream.fields == state
        saved.append((got, expected, items, keys, changes, edits))
        audit(stream)
    for got, expected, items, keys, changes, edits in saved:
        assert got == expected and list(items) == keys and changes == edits
    assert supplied == snapshot
    return sum(len(frame[0]) for frame in frames)


def hand():
    def score(x, read):
        if x < 0:
            return read("fee")
        if x & 1:
            base, gate = read("base"), read("gate")
        else:
            gate, base = read("gate"), read("base")
        return base + x * read("fee" if gate else "rate")

    stream = kernel.make(score, lambda v: -v, FIELDS, 3, 2)
    first = stream.apply((1, 0, 0, -1), {})
    assert first == (1, 2, 0)
    assert stream.apply((1, 0, 0, -1), {"gate": 1, "fee": -1}) == (0, 1, 2)
    assert first == (1, 2, 0)
    hot = tuple(range(96))
    stream = kernel.make(score, post, FIELDS, None, 100)
    original = stream.apply(hot + (-1,), {})
    assert not stream.owner and stream.probe in hot
    assert stream.apply((-1,) + hot[::-1], {}) == original[::-1]
    assert len(stream.groups) == 2
    common = stream.owner[0]
    assert stream.owner[1] is common and len(common.answers) == 96
    epoch = stream.epoch
    assert stream.apply(hot + (-1,), {"fee": 10}) == original[:-1] + (post(10),)
    assert stream.epoch is epoch and stream.owner[0] is common
    audit(stream)
    assert stream.apply((), {"fee": 11}) == ()
    assert stream.apply((2,), {}) == (original[2],)
    assert stream.stale and common.valid and common.epoch is stream.epoch
    assert stream.apply(hot[::-1], {}) == original[-2::-1]
    assert not stream.stale and len(stream) == len(hot)
    audit(stream)

    frames = [(hot + (-1,), {}), (hot, {}), ((1,), {"gate": 1}),
              (hot, {"gate": 0}), (hot[:90], {"gate": 1}),
              (hot[90:], {"fee": BIG}), ((), {"gate": 0}),
              ((-1,) + hot, {"base": -BIG})]
    total = 8 + 3 * 97 + 1 + 96 + verify(score, FIELDS, None, 100, frames)

    # Cover every ordered pair of eight settings. Equal prices can hide a
    # change in which field must invalidate a key on the following request.
    states = [dict(gate=g, rate=r, fee=f)
              for g, r, f in product((0, 1), (-1, 1), (-1, 1))]
    keys = tuple(range(16)) + (-1,)
    frames = []
    for before, after in product(states, repeat=2):
        frames.extend([(keys, before), ((), after), ((0, 1, -1), {}),
                       (keys[::-1], before), (keys, after)])
    for cap in (1, 7, 17):
        total += verify(score, FIELDS, None, cap, frames)
    return total


def generated(seed, k, tracked):
    rng = Random(seed)
    pool = [-BIG, -2, -1, 0, 1, 2, 3, 4, BIG]
    frames = []
    for cycle in range(3):
        start = BIG * (cycle + 2)
        replacement = {name: rng.choice(pool) for name in FIELDS}
        changes = [{"gate": cycle}, replacement, {"unused": cycle},
                   {"rate": -cycle}, {"δ": rng.choice(pool)}, {"rate": -cycle}]
        batches = [
            rng.choices(pool, k=k or 0), list(range(start, start + 128)),
            rng.choices(pool, k=3), rng.choices(pool, k=97),
            rng.choices(pool + [start], k=10),
            list(range(-start, -start + 32)) + rng.choices(pool, k=33),
        ]
        for keys, edits in zip(batches, changes):
            rng.shuffle(keys)
            frames.append((tuple(keys), edits if tracked else {}))
    return frames


def check():
    total = hand()
    for seed in (1, 2):
        for score, fields in ((plain, None), (watched, FIELDS)):
            for k in (None, 1, 3):
                frames = generated(seed, k, fields is not None)
                for capacity in (0, 1, 7, 32, 128):
                    total += verify(score, fields, k, capacity, frames)

    # Many distinct keys can collapse to the same few post inputs.
    frames = [((1, 2, 0) * 340, {}), (tuple(range(100, 1124)), {}),
              ((1,) * 5, {}), ((2, 0, 1) * 340, {})]
    for cap in (0, 16):
        total += verify(lambda x, read: x % 4, {}, 5, cap, frames)
    # A single probe takes a real slot, even if all old slots are full.
    hot = tuple(range(96))
    fresh = tuple(range(1000, 1096))
    frames = [(hot, {}), (hot[::-1], {}), (fresh, {"base": BIG}),
              (hot, {}), (fresh, {}), (fresh[::-1], {"gate": 1})]
    total += verify(watched, FIELDS, None, 96, frames)
    # Tied frequent keys already in the cache get the remaining slots.
    crowded = (8, 9, 10, 11, 12, 13, 14, 15, 16) * 16 + (15,) * 8
    source = kernel.make(plain, post, None, None, 3)
    assert source.apply((11, 14, 19), {}) == tuple(post(plain(x)) for x in (11, 14, 19))
    for batch in (crowded, crowded[::-1]):
        assert source.apply(batch, {}) == tuple(post(plain(x)) for x in batch)
        assert set(source.owner) == {11, 14, 15}
        audit(source)
    total += 3 + 2 * len(crowded)
    # A different key away from all sampled positions can win the frame.
    same = (0,) * 256
    almost = same[:29] + (1,) + same[30:]
    frames = [(same, {}), (almost, {}), ((0,), {}), (same, {})]
    for k in (None, 1):
        for cap in (0, 1):
            total += verify(plain, None, k, cap, frames)
    assert total < 80_000


if __name__ == "__main__":
    check()
