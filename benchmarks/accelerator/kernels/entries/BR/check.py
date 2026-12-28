"""Bounded differential checks for all four stream modes."""

from itertools import product
from random import Random

import kernel


BIG = 1 << 140


def reference(score, post, fields, k, items):
    if fields is None:
        outputs = tuple(post(score(x)) for x in items)
    else:
        outputs = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return outputs
    return tuple(sorted(range(len(items)), key=lambda i: (-outputs[i], i))[:k])


def verify(reply, expected):
    assert type(reply) is tuple and all(type(x) is int for x in reply)
    assert reply == expected, (reply, expected)


def check_storage(engine, capacity):
    memo = engine.memo
    assert len(memo) <= capacity and len(memo.posts) <= capacity
    for key, names in memo.deps.items():
        assert key in memo
        assert all(key in memo.users[name] for name in names)
    for name, keys in memo.users.items():
        assert all(name in memo.deps[key] for key in keys)
    if engine.items is None:
        assert engine.rank is None and engine.reply is None and engine.positions is None
    else:
        assert len(engine.items) <= capacity and len(engine.reply) <= capacity
        assert all(x in memo for x in engine.items)
    if engine.rank is not None:
        rank = engine.rank
        assert rank.values == [memo[x] for x in engine.items]
        assert rank.k <= len(rank.order) <= rank.limit <= capacity
        assert rank.order == sorted(range(len(rank.values)),
                                    key=rank.values.__getitem__)[:len(rank.order)]
        assert rank.levels == [rank.values[i] for i in rank.order]


def exercise(score, post, initial, k, capacity, frames, manual=None):
    fields = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, capacity)
    assert initial == original
    retained = []
    count = 0
    for number, (items, changes) in enumerate(frames):
        before = list(items), changes.copy()
        if fields is not None:
            fields.update(changes)
        expected = reference(score, post, fields, k, items)
        if manual is not None:
            assert expected == manual[number]
        reply = engine.apply(items, changes)
        verify(reply, expected)
        assert before == (list(items), changes) and initial == original
        check_storage(engine, capacity)
        retained.append((reply, expected))
        count += len(items)
    for reply, expected in retained:
        verify(reply, expected)
    return count


def hand_checks():
    def choose(x, read):
        return -x if x < 0 else read("b" if read("sel") else "a")

    items = (0, -8, 0, -5)
    edits = ({}, {"sel": 1}, {"a": 80}, {"b": 12}, {"b": -1})
    frames = tuple((items, change) for change in edits)
    state = {"sel": 0, "a": 4, "b": 5}
    ranked = ((1, 0), (1, 0), (1, 0), (0, 2), (1, 3))
    full = ((2, 4, 2, 2),) * 3 + ((6, 4, 6, 2), (-1, 4, -1, 2))
    count = 0
    for cap in (0, 1, 4):
        for k, answers in ((None, full), (2, ranked)):
            count += exercise(choose, lambda x: x // 2, state, k, cap, frames, answers)

    tied = tuple(((0,) * 15 + (x,), {}) for x in (0, BIG, -BIG))
    leaders = tuple(range(6))
    count += exercise(lambda x: x, project, None, 6, 16, tied,
                      (leaders, (15, 0, 1, 2, 3, 4), leaders))

    # A private copy must be independent of later caller writes and other streams.
    owner = {"a": 4, "b": 5, "sel": 0}
    first = kernel.make(choose, abs, owner, None, 1)
    second = kernel.make(choose, abs, owner, None, 1)
    owner["a"] = 99
    verify(first.apply((0,), {}), (4,))
    verify(second.apply((0,), {"a": 6}), (6,))
    verify(first.apply((0,), {}), (4,))
    count += 3
    empty_watch = (((), {}), ((BIG,), {}), ((-BIG, BIG), {}), ((), {}))
    return count + exercise(lambda x, read: x, abs, {}, None, 1, empty_watch)


def plain(x):
    return x if x % 7 == 0 else x % 19 - 9


def watched(x, read):
    if x % 7 == 0:
        return x
    side = "east" if (x + read("gate")) % 3 else "west"
    value = read(side)
    if value < 0:
        return value + read("extra") + read(side)
    return x % 13 + value


def project(x):
    return 0 if -8 <= x <= 8 else (x // 5) * 3


def mixed(rng, k, watching):
    items = ()
    keys = (-BIG, BIG, -3, -1, 0, 1, 4, 7, 12, 14, 21)
    names = ("east", "west", "extra", "gate")
    for t in range(30):
        if t % 5 == 0:
            n = rng.randrange(k or 0, 38)
            if k is None and t in (0, 15):
                n = 0
            items = tuple(rng.choice(keys) for _ in range(n))
        elif t % 5 == 2:
            items = items[::-1]
        elif t % 5 == 4 and items:
            j = rng.randrange(len(items))
            items = items[:j] + (rng.choice(keys),) + items[j + 1:]
        changes = {}
        if watching:
            if t % 6 == 1:
                changes = {"gate": 1}
            elif t % 6 == 2:
                changes = {"gate": 1}
            elif t % 6 == 3:
                changes = {rng.choice(names): rng.randrange(-20, 21)}
            elif t % 6 == 4:
                changes = {f: rng.choice(keys) for f in names}
        yield items, changes


def flat_ranking():
    def by_field(x, read):
        return read(str(x))

    n = 256
    fields = {str(i): 0 for i in range(n)}
    fixed = tuple(range(n))
    steps = [{}, {"255": BIG, "254": BIG}, {"254": BIG + 1000},
             {"254": BIG}, {"253": BIG}, {"255": 0}]
    # Drain a reserve in small batches, then cross both cutoffs under ties.
    steps.extend({str(i): -BIG for i in range(j, j + 8)} for j in range(0, 48, 8))
    steps.extend(({"255": -BIG, "0": BIG, "1": BIG}, {"254": 0, "1": 0},
                  {str(i): (i % 3 - 1) * BIG for i in range(n)},
                  {str(i): 0 for i in range(n)}))
    frames = tuple((fixed, changes) for changes in steps)
    count = 0
    for k in (1, 191, n):
        count += exercise(by_field, project, fields, k, n, frames)

    # A single key may cover many winning and nonwinning positions.
    many = tuple(i % 19 for i in range(n))
    frames = ((many, {}), (many, {"3": BIG}), (many, {"3": -BIG}),
              (many[::-1], {}), (many, {"3": 0, "2": BIG}))
    count += exercise(by_field, project, fields, 170, n, frames)

    # Changes to item identity can leave postprocessed levels exactly equal.
    rng = Random(2)
    items = [0] * n
    stream = []
    for t in range(35):
        for _ in range(1 + t % 7):
            items[rng.randrange(n)] = rng.choice((-BIG, -1, 0, 1, BIG))
        stream.append((tuple(items), {}))
    stream.extend(((tuple(reversed(items)), {}), (tuple(items[:191]), {}),
                   (fixed + fixed, {}), (fixed, {})))
    count += exercise(lambda x: x, project, None, 191, n, stream)
    return count


def main():
    count = hand_checks() + flat_ranking()
    for seed in (1, 2):
        rng = Random(seed)
        for initial in (None, {"east": 1, "west": -3, "extra": 7, "gate": 0}):
            score = plain if initial is None else watched
            for k, capacity in product((None, 1, 4, 17), (0, 1, 6, 24, 128)):
                count += exercise(score, project, initial, k, capacity,
                                  mixed(rng, k, initial is not None))
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
