"""Deterministic checks against fresh per-position evaluation."""

from itertools import product
from random import Random

import kernel


def _bounds(stream, cap, items, expected):
    values = stream.values
    sources = set(values) | values.known
    for keys in values.users.values():
        sources.update(keys)
    assert values.current is None
    assert len(sources) <= cap and len(values.post) <= cap
    if stream.items is None:
        assert stream.reply is stream.members is stream.positions is stream.rank is None
        return
    assert cap and stream.items == items and len(items) <= cap
    assert set(items) <= values.keys()
    assert tuple(values[x] for x in items) == expected
    if stream.positions is not None:
        assert set(stream.positions) == set(items)
        for key, group in stream.positions.items():
            assert group == [i for i, x in enumerate(items) if x == key]
    rank = stream.rank
    if rank is not None:
        assert rank.levels == sorted(rank.groups)
        covered = []
        for level, group in rank.groups.items():
            assert group and group == sorted(group)
            for i in group:
                assert rank.pending.get(items[i], expected[i]) == level
                covered.append(i)
        assert sorted(covered) == list(range(len(items)))
        assert all(values[x] != raw_level for x, raw_level in rank.pending.items())


def _run(score, post, initial, k, cap, frames, manual=None, inspect_frame=None):
    state = None if initial is None else initial.copy()
    given = None if initial is None else initial.copy()
    stream = kernel.make(score, post, given, k, cap)
    assert given == state
    if given is not None:
        given.clear()  # Exercising ownership of the initial dictionary.
    history = []
    total = 0
    for step, (items, changes) in enumerate(frames):
        total += len(items)
        before = list(items), list(changes.items())
        if state is None:
            expected = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            expected = tuple(post(score(x, state.__getitem__)) for x in items)
        reply = expected
        if k is not None:
            positions = sorted(range(len(items)), key=lambda i: (-expected[i], i))
            reply = tuple(positions[:k])
        if manual is not None:
            assert reply == manual[step]
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == reply, (step, k, cap, got, reply)
        _bounds(stream, cap, items, expected)
        if inspect_frame:
            inspect_frame(step, stream)
        history.append((got, reply, items, changes, before))
    for got, reply, items, changes, before in history:
        assert got == reply
        assert (list(items), list(changes.items())) == before
    return total


def _hand():
    def score(x, read):
        if x == 1:
            return read("right" if read("flip") else "left")
        if x == 2:
            return 11
        return read("third" if x == 3 else "fourth")

    state = dict(left=3, right=5, flip=0, third=12, fourth=4)
    changes = [
        {}, dict(flip=1, left=30), dict(right=9), dict(right=10),
        dict(third=0), dict(right=0), dict(fourth=12), dict(flip=0)
    ]
    frames = [((1, 2, 1, 3, 4), change) for change in changes]
    full = [(0, 1, 0, 1, 0)] * 3 + [
        (1, 1, 1, 1, 0), (1, 1, 1, 0, 0), (0, 1, 0, 0, 0),
        (0, 1, 0, 0, 1), (1, 1, 1, 0, 1)
    ]
    top = [(1, 3)] * 3 + [(0, 1), (0, 1), (1, 0), (1, 4), (0, 1)]
    return sum(_run(score, lambda v: int(v >= 10), state, k, cap, frames, manual)
               for k, manual in ((None, full), (2, top)) for cap in (0, 1, 4, 5))


def _index_cycle():
    items = tuple(range(40))
    state = {str(i): v for i, v in enumerate([90, 90, 80, 70] + [0] * 36)}
    changes = [
        {}, {"0": 99}, {"4": 60}, {"2": 106}, {"2": 95},
        {"5": 70}, {"4": 20}, {"4": 60}, {"1": -10},
        {str(i): 200 for i in range(6, 36)}, {"9": 210},
        {str(i): 0 for i in range(6, 36)}, {str(i): 120 for i in range(6, 36)}
    ]
    frames = [(items, change) for change in changes]

    def check(step, stream):
        if step <= 3 or step == 12:
            assert stream.positions is stream.rank is None
        else:
            assert stream.rank is not None
            assert stream.grace == (step in (9, 11))
            if step in (5, 6, 7, 8):
                assert len(stream.rank.pending) == (1, 2, 1, 0)[step - 5]

    return _run(lambda i, read: read(str(i)), lambda v: v // 10, state, 4,
                len(items), frames, inspect_frame=check)


def _ties():
    items = (1, 0, 2, 1, 0, 2, 1)
    initial = dict.fromkeys("012", -1)
    frames = [(items, dict(zip("012", levels)))
              for levels in product((-1, -2, 1 << 98), repeat=3)]
    return sum(_run(lambda x, read: read(str(x)), lambda v: -v, initial,
                    k, len(items), frames) for k in (None, 1, 3, len(items)))


def _watched(x, read):
    if x % 9 == 0:
        return x << 115
    name = str((x + read("shift")) % 12)
    y = read(name)
    if y % 3:
        return y - x
    return read(name) + read(str((x - y) % 12))


def _random_frames(rng, initial, k):
    state = initial.copy() if initial else {}
    big = 1 << 137
    domain = list(range(-8, 10)) + [big, -big, 0, 1, 1, 1]
    frames = []
    for step in range(40):
        if step == 0:
            items = (1,) * (k or 1)
        elif step % 10 == 4:
            items = tuple(rng.choices(domain, k=rng.randint(max(8, k or 0), 24)))
        elif step % 10 == 2 and step > 10:
            items = tuple(reversed(items))
        elif step == 10 and k is None:
            items = ()
        elif step == 20:
            items = tuple(rng.choices(domain, k=27))
        elif step % 3 == 1:
            items = tuple(list(items))
        changes = {}
        if state:
            key = rng.choice(tuple(state))
            if step % 8 == 1:
                changes[key] = state[key]
            elif step % 8 == 3:
                changes = {name: rng.choice(domain) for name in state}
            elif step % 8 == 5:
                changes["shift"] = state["shift"] + 1
            elif step % 8:
                changes[key] = rng.choice(domain)
            state.update(changes)
        frames.append((items, changes))
    return frames


def main():
    total = _hand() + _index_cycle() + _ties()
    watched = {str(i): i - 6 for i in range(12)}
    watched["shift"] = 0
    modes = ((lambda x: x * x - 3, None), (_watched, watched),
             (lambda x, read: -x, {}))
    for seed, post in ((1, lambda v: v), (2, lambda v: int(v >= 3))):
        rng = Random(seed)
        for score, initial in modes:
            for k in (None, 1, 5):
                frames = _random_frames(rng, initial, k)
                for cap in (0, 1, 5, 24, 1 << 100):
                    total += _run(score, post, initial, k, cap, frames)
    assert total < 80_000


if __name__ == "__main__":
    main()
