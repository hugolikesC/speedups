"""Small deterministic differential tests for all stream modes."""

from random import Random

import kernel


def direct(score, post, fields, k, items):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def invariants(stream, fields, capacity):
    table = stream.values
    assert table.fields == fields and len(table) <= capacity
    assert table.post.cache_info().currsize <= capacity
    assert capacity or stream.items is None
    assert table.edges.keys() <= table.keys()
    for group in table.users.values():
        assert group <= table.keys()
    for key, edges in table.edges.items():
        assert all(key in group for group in edges)
    if stream.items is None:
        assert stream.answer is stream.sites is stream.order is None
        assert stream.buffer is stream.heads is stream.cutoff is None
    else:
        assert len(stream.items) <= capacity and set(stream.items) <= table.keys()
        if stream.sites is None and stream.all_active:
            assert set(stream.items) == table.keys()
        if stream.k is not None:
            last = stream.answer[-1]
            key = stream.items[last]
            assert stream.cutoff == (-table[key], last, key)
        if stream.sites is not None:
            expected = {}
            for i, key in enumerate(stream.items):
                expected.setdefault(key, []).append(i)
            assert stream.sites == expected
            if stream.order is not None:
                heads = {x: (-table[x], ps[0], x) for x, ps in expected.items()}
                assert heads == stream.heads
                assert sorted(heads.values()) == stream.order


def run(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    supplied = None if fields is None else fields.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied:
        supplied.clear()  # Exercise ownership of the initial field snapshot.
    saved = []
    count = 0
    for turn, (items, changes) in enumerate(frames):
        snapshot = (tuple(list(items)), changes.copy())
        if fields is not None:
            fields.update(changes)
        expected = direct(score, post, fields, k, items)
        if hand is not None:
            assert expected == hand[turn]
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (turn, k, capacity, items, changes, expected, answer)
        assert snapshot == (items, changes)
        invariants(stream, fields, capacity)
        saved.append((answer, expected, items, changes, snapshot))
        count += len(items)
    for actual, expected, items, changes, snapshot in saved:
        assert actual == expected and snapshot == (items, changes)
    return count


def hand_checks():
    def score(key, read):
        if key == 1:
            return read("a") if read("switch") else read("b")
        if key == 2:
            return read("b") + read("b")
        return -key

    initial = {"a": 8, "b": 3, "switch": 1}
    items = (1, 2, 1, 0, 4)
    frames = (
        (items, {}),
        (items, {"switch": 0, "a": 10}),
        (items, {"b": 0}),
        ((2, 0, 4, 1, 1), {"switch": 1, "a": 1, "b": 0}),
    )
    full = ((4, 3, 4, 0, -2), (1, 3, 1, 0, -2), (0, 0, 0, 0, -2), (0, 0, -2, 0, 0))
    ranked = ((0, 2, 1), (1, 0, 2), (0, 1, 2), (0, 1, 3))
    total = 0
    for cap in (0, 1, 4, 5):
        for k, answers in ((None, full), (3, ranked)):
            total += run(score, lambda v: v // 2, initial, k, cap, frames, answers)
    return total


BIG = 1 << 250
NAMES = tuple("f" + str(i) for i in range(9))


def plain(x):
    return x if x < 0 else x % 7 - 2


def empty(x, read):
    return plain(x)


def watched(x, read):
    if x % 5 == 0:
        return x
    i = x % 9
    gate = read(NAMES[i])
    if gate & 1:
        return x - read(NAMES[(i + 1) % 9]) + read(NAMES[i])
    return read(NAMES[(i + 2) % 9]) - x % 5


def post(v):
    return v // 3 if v % 4 else 0


def varied(rng, initial, k):
    state = dict(initial or {})
    keys = (-BIG, BIG, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8)
    frames = []
    for turn in range(24):
        if turn % 6 == 0:
            items = (BIG,) * (k or 0)
        elif turn % 6 == 1:
            items = keys + (BIG, -BIG, 1)
        elif turn % 6 == 2:
            items = tuple(reversed(items))
        elif turn % 6 == 5:
            items = tuple(rng.choices(keys, k=rng.randint(k or 0, 22)))
        else:
            items = tuple(list(items))
        changes = {}
        if state:
            if turn % 6 == 3:
                changes = {name: rng.choice(keys) for name in NAMES}
            elif turn % 6 == 4:
                name = rng.choice(NAMES)
                changes = {name: state[name]}
            elif turn % 6 != 2:
                name = rng.choice(NAMES)
                changes = {name: state[name] + 1}
            state.update(changes)
        frames.append((items, changes))
    return frames


def local_frames(rng, watched_mode):
    items = [0, 1] * 10 + [2] * 18 + [i % 32 for i in range(99)]
    frames = []
    for turn in range(19):
        changes = {}
        if turn == 1:
            items[127] = -BIG
        elif turn == 2:
            items[2], items[3] = items[3], items[2]
        elif turn == 3:
            items[63], items[64], items[136] = BIG, BIG, 31
        elif turn == 8:
            items = list(range(137))
        elif turn == 9:
            items[-1] = -BIG
        elif turn == 12:
            items[:13] = [-BIG] * 13
        elif turn >= 4 and turn % 3:
            for pos in rng.sample(range(len(items)), rng.randint(1, 5)):
                items[pos] = rng.randrange(-20, 32)
        if watched_mode and turn >= 3:
            if turn in (7, 15):
                changes = {str(i): rng.randrange(-4, 5) for i in range(32)}
            else:
                changes = {str((turn - 1) % 32): rng.choice((0, BIG, -BIG, turn))}
        frames.append((tuple(items), changes))
    return frames


def duplicate_tails():
    # Moving the second occurrence of a winner changes the reply even when
    # every key's first position and score stay fixed.
    fields = {str(i): 0 for i in range(36)}
    fields.update({"0": 20, "1": 18, "2": 2})
    base = (0, 1, 0, 1) + (2,) * 18 + tuple(range(3, 36)) * 4
    moved = (0, 1, 1, 0) + base[4:]
    frames = (
        (base, {}),
        (base, {"0": 21, "2": 3}),
        (base, {"2": 6}),
        (base, {"2": 24}),
        (base, {"2": 0}),
        (moved, {}),
        (base, {"1": 20, "2": 2}),
        (moved, {"1": 2}),
    )
    score = lambda x, read: read(str(x))
    return sum(run(score, lambda x: x // 2, fields, k, len(base), frames)
               for k in (None, 1, 2, 19))


def main():
    total = hand_checks() + duplicate_tails()
    ordinary = {name: i - 4 for i, name in enumerate(NAMES)}
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, None), (empty, {}), (watched, ordinary)):
            for k in (None, 1, 5):
                frames = varied(rng, initial, k)
                for cap in (0, 1, 7, 39, 2**80):
                    total += run(score, post, initial, k, cap, frames)
    for mode in (False, True):
        initial = {str(i): 7 - i // 2 for i in range(32)} if mode else None
        score = (lambda x, read: read(str(x % 32))) if mode else (lambda x: 7 - x // 2)
        frames = local_frames(Random(1 + int(mode)), mode)
        for k in (None, 1, 9, 137):
            total += run(score, post, initial, k, 137, frames)
    assert total < 80000


if __name__ == "__main__":
    main()
