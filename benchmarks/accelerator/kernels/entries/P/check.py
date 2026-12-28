"""Small deterministic differential checks. Run with python3 -B check.py."""

from random import Random

import kernel


def identity(x):
    return x


def bucket(x):
    return x if x % 5 == 0 else x % 9 - 4


def watched(x, read):
    if x % 7 == 0:
        return x
    side = "left" if (x ^ read("gate")) & 1 else "right"
    offset = read(side)
    if offset & 2:
        offset += read("extra")
    return x * read(side) + offset


def oracle(score, post, fields, items, k):
    if fields is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, fields.__getitem__)) for x in items]
    if k is None:
        return tuple(values), values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k]), values


def invariants(stream, cap, values):
    memo = stream.values
    assert len(memo) <= cap
    assert memo.reads.keys() <= memo.keys()
    reverse = {}
    for key, names in memo.reads.items():
        for field in names:
            reverse.setdefault(field, set()).add(key)
    assert memo.users == reverse
    if cap:
        assert memo.project.cache_info().currsize <= cap
    if stream.previous is not None:
        items, scores, answer, proof = stream.previous
        assert len(items) == len(values) <= cap
        assert scores is None or scores == tuple(values)
        assert all(x in memo and memo[x] == value for x, value in zip(items, values))
        if proof is not None:
            upper, known = proof
            pairs = [(v, -i) for i, v in enumerate(values)]
            exact = sorted((pair for pair in pairs if pair > upper), reverse=True)
            assert known == tuple(exact)
            assert len(answer) <= len(known) <= max(16, 2 * len(answer))


def replay(score, post, initial, k, cap, frames, hand=None, sparse=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, cap)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # The stream must own its field state.
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if fields is not None:
            fields.update(changes)
        expected, values = oracle(score, post, fields, items, k)
        if hand is not None:
            assert expected == hand[step]
        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (step, k, cap, actual, expected)
        assert items == old_items and changes == old_changes and not supplied
        invariants(stream, cap, values)
        if sparse and step in sparse:
            assert stream.previous[1] is None
            assert len(stream.previous[3][1]) == sparse[step]
        saved.append((actual, expected, items, old_items, changes, old_changes))
        count += len(items)
    for got, want, items, old_items, changes, old_changes in saved:
        assert got == want and items == old_items and changes == old_changes
    return count


def small():
    n = replay(identity, identity, None, 3, 6,
               [((7, 9, 9, 9, 8), {}), ((9, 8, 9, 7), {}), ((1, 1, 2), {})],
               [(1, 2, 3), (0, 2, 1), (2, 0, 1)])

    def branch(x, read):
        return x + read("a" if read("pick") else "b")

    n += replay(branch, identity, {"pick": 1, "a": 7, "b": 6}, None, 3,
                [((2, 1, 2), {}), ((2, 1, 2), {"b": 9}),
                 ((), {"pick": 0}), ((2, 1), {"a": 0}),
                 ((1, 2), {"b": -4}), ((2,), {"pick": 1, "a": -7})],
                [(9, 8, 9), (9, 8, 9), (), (11, 10), (-3, -2), (-5,)])
    return n


def random_walk():
    rng = Random(1901)
    big = 1 << 193
    pool = list(range(-8, 10)) + [big, -big, 2**61 - 1, 2**62 - 2]
    initial = {"gate": -1, "left": 3, "right": big, "extra": 8}
    count = 0
    for score, fields in [(identity, None), (watched, initial), (lambda x, read: -x, {})]:
        for k in (None, 1, 5, 13):
            for cap in (0, 1, 8, 25, big):
                frames = []
                state = dict(fields or {})
                keys = []
                for step in range(21):
                    edits = {}
                    if state:
                        if step % 5 == 0:
                            edits = state.copy()
                        elif step % 5 == 1:
                            edits = {key: rng.choice(pool) for key in state}
                        elif step % 5 < 4:
                            edits[rng.choice(list(state))] = rng.choice(pool)
                        state.update(edits)
                    if step % 7 == 0:
                        keys = rng.choices(pool, k=k or 0)
                    elif step % 7 in (1, 5):
                        keys = rng.choices(pool, k=rng.randint(k or 0, 23))
                    elif step % 7 == 2:
                        rng.shuffle(keys)
                    elif step % 7 == 3:
                        keys.insert(rng.randrange(len(keys) + 1), rng.choice(pool))
                    elif step % 7 == 4 and len(keys) > (k or 0):
                        keys.pop(rng.randrange(len(keys)))
                    frames.append((tuple(keys), edits))
                count += replay(score, bucket, fields, k, cap, frames)
    return count


def seams():
    count = 0
    base = tuple(range(-97, 102))
    edited = base[41:] + base[:41]
    grown = edited[:178] + (72, 72, 7, -13) + edited[178:]
    shrunk = grown[:5] + grown[11:]
    swapped = shrunk[:100] + shrunk[100:104][::-1] + shrunk[104:]
    layouts = [base, edited, grown, shrunk, swapped, swapped, swapped[::-1]]
    for k in (None, 1, 11, 121):
        sparse = {1: 16, 2: 16} if k == 11 else None
        count += replay(identity, lambda x: x % 8, None, k, 205,
                        [(s, {}) for s in layouts], sparse=sparse)

    # A tied cutoff loses all its representatives, forcing a new selection.
    tied = (35,) * 42 + (1, 2, 3, 4) * 35
    lost = tied[42:]
    rich = lost[:22] + (999, 700, 700) * 23 + lost[22:]
    for k in (1, 13):
        count += replay(identity, identity, None, k, 225,
                        [(s, {}) for s in (tied, lost, rich, rich[1:] + rich[:1], lost)])

    def local(x, read):
        return read("bonus") if x == 0 else x % 12

    changes = [{}, {"bonus": 500}, {"bonus": 11}, {"idle": 78}, {"bonus": -20}]
    count += replay(local, identity, {"bonus": -1, "idle": 0}, 17, len(base),
                    [(base, change) for change in changes])
    return count


def periods():
    motif = (3, 3, -12, 888, 1, 1, 5)
    data = (motif * 22)[:-3]
    broken = data[:75] + (9999,) + data[76:]
    frames = [(data, {}), (broken, {}), ((11,) * 138, {}), (data[::-1], {})]
    count = 0
    for cap in (0, 1, len(data)):
        for k in (None, 6, 138):
            count += replay(identity, lambda x: x % 4, None, k, cap, frames)
    return count


def patch_walk():
    rng = Random(3701)
    data = list(range(133))
    frames = [(tuple(data), {})]
    for step in range(36):
        i = rng.randrange(len(data))
        kind = step % 6
        if kind == 0:
            cut = 89 if not step else i
            data = data[cut:] + data[:cut]
        elif kind == 1:
            data[i:i] = rng.choices(data, k=4)
        elif kind == 2:
            data[i:i + 6] = data[i:i + 6][::-1]
        elif kind == 3:
            del data[i:i + 4]
        elif kind == 4:
            data[-2] = data[i] + (1 << 140)
        else:
            data[0], data[-1] = data[-1], data[0]
        frames.append((tuple(data), {}))
    count = replay(identity, lambda x: x % 2, None, 12, 170, frames)

    def local(x, read):
        if x == 2:
            return read("a") if read("pick") else read("b")
        return x % 5

    edits = [{}, {"a": 98}, {"pick": 0, "b": 98}, {"a": 1},
             {"b": 0}, {"b": -1}, {"pick": 1, "a": 100}]
    for keys in (tuple(range(99)) + (2, 2), (2, 2) + tuple(range(99))):
        count += replay(local, identity, {"pick": 1, "a": 0, "b": 1}, 5, 130,
                        [(keys, edit) for edit in edits])
    return count


if __name__ == "__main__":
    total = small() + random_walk() + seams() + periods() + patch_walk()
    assert total < 40000
