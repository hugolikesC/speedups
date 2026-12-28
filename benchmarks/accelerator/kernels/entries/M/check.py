"""Deterministic small differential checks. Run with python3 -B check.py."""

from random import Random

import kernel


def _bounds(engine, items, fields, capacity):
    if not capacity:
        assert engine.fields == fields
        return
    store = engine.store
    assert len(store) <= capacity
    assert store.post.cache_info().currsize <= capacity
    if len(items) <= capacity:
        assert engine.items == items and set(items) <= store.keys()
        if engine.members is not None:
            assert set(engine.members) == set(items)
    else:
        assert engine.items is engine.members is engine.answer is engine.vector is None
    if fields is not None:
        assert fields == store.fields and not store.seen
        assert store.links.keys() == store.keys()
        assert sum(map(len, store.links.values())) == sum(map(len, store.users.values()))
        for users in store.users.values():
            assert users <= store.keys()
        for x, groups in store.links.items():
            assert all(x in group for group in groups)


def _check(score, post, initial, k, capacity, frames):
    given = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    proc = kernel.make(score, post, given, k, capacity)
    assert given == initial
    if given:
        # A change by the caller after construction must stay private.
        given[next(iter(given))] += 1 << 190
    snapshot = None if given is None else given.copy()
    saved = []
    for items, changes in frames:
        before = tuple(list(items)), changes.copy()
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            order = sorted(range(len(values)), key=lambda i: (-values[i], i))
            expected = tuple(order[:k])
        result = proc.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (len(saved), k, capacity, result, expected)
        assert before == (items, changes) and given == snapshot
        _bounds(proc, items, state, capacity)
        saved.append((result, expected, items, changes, before))
    for result, expected, items, changes, before in saved:
        assert result == expected and before == (items, changes)
    return tuple(entry[0] for entry in saved)


def _hand():
    def score(x, read):
        if x == 1:
            return read("right" if read("side") else "left")
        return read("low") if x == 2 else 10

    def post(x):
        return x // 10

    initial = {"left": 52, "right": 56, "low": 31, "side": 0}
    a = (2, 1, 2, 1, 3, 4, 5, 6)
    b = (1, 2, 1, 2, 3, 4, 5, 6)
    frames = ((a, {}), (a, {"low": 42}), (a, {"side": 1, "left": 0}),
              (a, {"left": -90}), (a, {"low": 51}), (a, {"right": 49}),
              (b, {}), (b, {"right": 50}), (a, {}))
    wins = ((1, 3), (1, 3), (1, 3), (1, 3), (0, 1), (0, 2),
            (1, 3), (0, 1), (0, 1))
    for c in (0, 1, 6, 8):
        assert _check(score, post, initial, 2, c, frames) == wins
        rows = _check(score, post, initial, None, c, frames)
        assert rows[0] == (3, 5, 3, 5, 1, 1, 1, 1)
        assert rows[5] == (5, 4, 5, 4, 1, 1, 1, 1)


def _identity(x):
    return x


def _rank_edges():
    # More than k positions on the boundary, before and after a deletion.
    tied = (7,) * 21
    rows = (tied, (7, 13, 7, 13) + tied, (13, 7, 7) + tied, tied,
            tuple(range(-50, -30)), (-5,) * 20, (1 << 350,) * 14, (0, -1, 0))
    wins = _check(_identity, _identity, None, 3, 25, tuple((x, {}) for x in rows))
    assert wins[1:3] == ((1, 3, 0), (0, 1, 2))
    assert wins[4] == (19, 18, 17) and wins[-1] == (0, 2, 1)
    empty = (((), {}), ((0, -1, -1), {}), ((), {}), ((), {}))
    for c in (0, 1, 4):
        _check(lambda x, read: x, _identity, {}, None, c, empty)


def _promotions():
    def score(x, read):
        return read(str(x))

    # A tie at a later position cannot displace the last winner. A drop
    # below the former boundary can bring an unobserved runner-up into play.
    unique = tuple(range(64))
    initial = {str(x): 100 - x for x in unique}
    edits = ({}, {"10": 97}, {"20": 101}, {"0": -100},
             {"30": 100, "40": 100}, {"20": -500}, {"1": 1000})
    wins = _check(score, _identity, initial, 4, 64,
                  tuple((unique, change) for change in edits))
    assert wins[1] == (0, 1, 2, 3) and wins[3] == (20, 1, 2, 3)

    # A promoted key can have more than k positions on either side of a tie.
    repeated = (7, 4, 5, 1, 1, 2, 3, 0) * 10
    edits = ({}, {"7": 100}, {"0": 101}, {"7": 102}, {"7": -4},
             {"1": 101, "2": 101, "3": 101}, {"0": 1}, {"4": 99})
    wins = _check(score, _identity, initial, 5, 80,
                  tuple((repeated, change) for change in edits))
    assert wins[1] == (0, 7, 8, 15, 16) and wins[3] == (0, 8, 16, 24, 32)


def _sparse_ties(rng):
    def score(x, read):
        return read(str(x))

    total = 0
    for distinct in (15, 64):
        fields = {str(i): rng.randint(-3, 3) for i in range(distinct)}
        row = [i % distinct for i in range(64)]
        rng.shuffle(row)
        frames = []
        for i in range(28):
            if i in (8, 18):
                rng.shuffle(row)
            picked = rng.sample(range(distinct), rng.randint(1, 4))
            edits = {str(x): rng.randint(-3, 3) for x in picked}
            frames.append((tuple(row), edits))
        _check(score, _identity, fields, 6, 64, frames)
        total += sum(len(items) for items, _ in frames)
    return total


def _plain(x):
    return (x // 3) * 2 + x % 5


def _watched(x, read):
    if x % 11 == 0:
        return x
    names = ("a", "b", "c", "d")
    first = (x + read("route")) % 4
    value = read(names[first])
    if read(names[first]) % 3 == 0:
        value += read(names[(first + 1) % 4])
    elif value & 1:
        value -= read("offset")
    return value + x // 2


def _post(x):
    return x // 7


def _frames(rng, initial, k):
    pool = tuple(range(-15, 16)) + (1 << 130, -(1 << 240), 1 << 240)
    fields = {} if initial is None else initial.copy()
    row = [rng.choice(pool) for _ in range(22)]
    frames = []
    for i in range(30):
        phase = i % 10
        if phase == 2:
            rng.shuffle(row)
        elif phase == 3 and len(row) < 28:
            row.insert(rng.randrange(len(row) + 1), rng.choice(pool))
        elif phase == 4 and len(row) > (k or 0):
            row.pop(rng.randrange(len(row)))
        elif phase == 5 and row:
            row[rng.randrange(len(row))] = rng.choice(pool)
        elif phase == 7:
            row = [rng.choice(pool) for _ in range(k or 0)]
        elif phase == 8:
            row = [rng.choice(pool) for _ in range(rng.randint(14, 28))]
        changes = {}
        if fields:
            if phase in (0, 4):
                changes = {rng.choice(tuple(fields)): rng.choice(pool)}
            elif phase == 1:
                changes = {"route": fields["route"] + 1}
            elif phase == 3:
                changes = fields.copy()
            elif phase == 6:
                changes = {"b": fields["b"] + 1, "offset": rng.choice(pool)}
            elif phase in (7, 9):
                changes = {name: rng.choice(pool) for name in fields}
            fields.update(changes)
        frames.append((tuple(row), changes))
    return frames


def main():
    _hand()
    _rank_edges()
    _promotions()
    fields = {"route": 2, "a": -1, "b": 10, "c": 3, "d": 9, "offset": 12}
    count = 0
    for seed in (1, 2):
        rng = Random(seed)
        count += _sparse_ties(rng)
        for initial, score in ((None, _plain), (fields, _watched)):
            for k in (None, 1, 4, 12):
                frames = _frames(rng, initial, k)
                for capacity in (0, 1, 6, 24, 1 << 110):
                    _check(score, _post, initial, k, capacity, frames)
                    count += sum(len(row) for row, _ in frames)
    assert count < 75000


if __name__ == "__main__":
    main()
