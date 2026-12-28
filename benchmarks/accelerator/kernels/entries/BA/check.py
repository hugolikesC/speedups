"""Small correctness checks for the stream kernel."""

from random import Random

import kernel


BIG = 1 << 229


def watched(x, read):
    kind = x % 5
    if kind == 0:
        return x
    if kind == 1:
        selected = "left" if read("gate") % 2 else "right"
        return x + read(selected) - read("gate")
    if kind == 2:
        return read("left") + read("left") - x
    if kind == 3:
        return x * read("right") + read("left")
    return read("extra") + x % 9


def fold(v):
    return -v if v % 4 == 0 else (v * v) % 13


def direct(items, score, post, state, k):
    if state is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, state.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def bounds(stream, cap, state):
    assert len(stream.source) <= cap
    assert stream.fields == state
    if cap:
        assert len(stream.poster) <= cap
    else:
        assert stream.poster is None
    if stream.last is None:
        assert stream.reply is None and stream.values is None
    else:
        assert len(stream.reply) <= len(stream.last) <= cap
        assert tuple(stream.source[x] for x in stream.last) == stream.values
    for field, group in stream.users.items():
        assert field in state and group <= stream.source.keys()
    if stream.untracked:
        assert not stream.users


def run(score, post, initial, k, cap, frames):
    state = None if initial is None else initial.copy()
    caller = None if initial is None else initial.copy()
    stream = kernel.make(score, post, caller, k, cap)
    assert caller == state
    if caller is not None:
        # Caller owns this dictionary and can reuse it immediately.
        caller.clear()
        caller["changed by caller"] = BIG
    history = []
    count = 0
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        expected = direct(items, score, post, state, k)
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (k, cap, items, changes, got, expected)
        assert (items, changes) == before
        bounds(stream, cap, state)
        history.append((got, expected, items, changes, before))
        count += len(items)
    for got, expected, items, changes, before in history:
        assert got == expected and (items, changes) == before
    if caller is not None:
        assert caller == {"changed by caller": BIG}
    return count, stream


def hand():
    def identity(x):
        return x

    def switch(x, read):
        return x + read("a" if read("gate") else "b")

    keys = (9, 2, 9, 1, 0, 2)
    top = kernel.make(lambda x: x % 4, lambda v: 7 - v * v, None, 3, 6)
    assert top.apply(keys, {}) == (4, 0, 2)
    count = len(keys)

    state = {"gate": 0, "a": 99, "b": -3}
    changes = [{}, {"a": 9}, {"gate": 1}, {}, {"b": BIG},
               {"a": -BIG}, {"gate": 0}, {"a": -1}, {"b": 5}, {}]
    frames = [(keys if i != 2 else (), edit) for i, edit in enumerate(changes)]
    n, stream = run(switch, identity, state, None, 8, frames)
    assert stream.reply == (14, 7, 14, 6, 5, 7)
    count += n

    # A change invalidates one entry across an empty frame.
    state = {"gate": 1, "left": 2, "right": -6, "extra": 0}
    frame = (0, 1, 2, 4)
    seq = [({}, frame), ({"gate": 0}, ()), ({}, frame),
           ({"left": -4}, frame), ({"right": BIG}, frame), ({}, frame)]
    n, _ = run(watched, identity, state, None, 4, [(f, c) for c, f in seq])
    count += n

    # Old hits, duplicate misses, an oversized fill and later invalidation.
    seq = [((0, 1, 2), {}), ((2, 3, 1, 4, 5, 3, 6), {}),
           ((4, 1, 5, 6), {"extra": BIG}), ((5, 5, 4), {"right": 7})]
    for k in (None, 1, 3):
        n, _ = run(watched, fold, state, k, 3, seq)
        count += n
    n, _ = run(lambda x, read: -x, fold, {}, 3, BIG, [(keys, {}), (keys[::-1], {})])
    return count + n


def sampling():
    keys = tuple(range(512))
    n, distinct = run(lambda x: x, fold, None, None, 512, [(keys, {})])
    assert set(distinct.poster) == set(range(16)) | set(range(256, 272))
    m, shared = run(lambda x: x % 8, fold, None, 7, 512, [(keys, {})])
    assert set(shared.poster) == set(range(8)) and shared.poster.block == 128
    # Only the pilot positions are fresh. This defeats the sampling rule.
    def periodic(x):
        return x if x % 256 < 16 else 1

    p, deceptive = run(periodic, fold, None, 3, 512, [(keys, {})])
    assert deceptive.poster == distinct.poster and deceptive.poster.block == 16
    count = n + m + p

    # Probe, direct path, sustained sharing, then fresh scores. Cuts split
    # probes across frames and also put transitions inside a single frame.
    def phases(x):
        return x % 6 if 256 <= x < 583 else x

    cuts = (0, 6, 16, 69, 256, 263, 401, 592, 880, 940)
    frames = [(tuple(range(a, b)), {}) for a, b in zip(cuts, cuts[1:])]
    for cap in (0, 1, 6, 960):
        n, _ = run(phases, fold, None, 3, cap, frames)
        count += n
    return count


def inputs(rng, k, initial):
    state = None if initial is None else initial.copy()
    pool = (BIG, -BIG, BIG + 1, -1, -2) + tuple(range(-11, 21))
    low = k or 0
    previous = ()
    for step in range(24):
        shape = step % 8
        if shape == 0:
            items = tuple(rng.choice(pool) for _ in range(64))
        elif shape == 1:
            items = previous
        elif shape == 2:
            items = previous[::-1]
        elif shape == 3:
            items = tuple(rng.choice(pool) for _ in range(low))
        elif shape == 4:
            items = (rng.choice(pool),) * (low + 3)
        elif shape == 5:
            items = tuple(range(step - 24, step + 4))
        else:
            items = tuple(rng.choice(pool) for _ in range(rng.randint(low, 38)))
        changes = {}
        if state is not None:
            edit = step % 6
            if edit == 1:
                changes = state.copy()
            elif edit == 2:
                changes = {"gate": state["gate"] + 1}
            elif edit == 3:
                changes = {name: state[name] + rng.choice((-BIG, -1, 1, BIG))
                           for name in state}
            elif edit == 4:
                changes = {rng.choice(tuple(state)): rng.choice(pool)}
            elif edit == 5:
                changes = {"right": -state["right"], "extra": state["extra"]}
            state.update(changes)
        previous = items
        yield items, changes


def main():
    total = hand() + sampling()
    initial = {"gate": 0, "left": -BIG, "right": BIG + 1, "extra": -2}
    for seed in (1, 2):
        for fields, score in ((None, lambda x: x // 3), (initial, watched)):
            for k in (None, 1, 4, 12):
                frames = list(inputs(Random(seed), k, fields))
                for cap in (0, 1, 7, 41, 256):
                    n, _ = run(score, fold, fields, k, cap, frames)
                    total += n
    assert total < 80000


if __name__ == "__main__":
    main()
