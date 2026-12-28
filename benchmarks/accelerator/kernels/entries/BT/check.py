"""Small independent frame oracles and index invariants."""

from itertools import product
from random import Random

import kernel


def exact(actual, expected):
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)


def oracle(values, k):
    if k is None:
        return values
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def limits(engine, cap):
    frame = engine.frame
    if not cap:
        assert frame is None
        return False
    memo = engine.source
    keys = set(memo)
    if memo.seen is not None:
        keys.update(memo.seen)
    for group in memo.readers.values():
        keys.update(group)
    if frame is not None:
        assert len(frame.items) <= cap
        keys.update(frame.items)
        keys.update(frame.pending)
        if frame.positions is not None:
            keys.update(frame.positions)
            if frame.unique:
                assert len(frame.positions) == len(frame.items)
                assert all(frame.positions[x] == i for i, x in enumerate(frame.items))
            else:
                assert sum(map(len, frame.positions.values())) == len(frame.items)
                for key, positions in frame.positions.items():
                    assert all(frame.items[i] == key for i in positions)
        if frame.base is not None:
            assert frame.others == {i for i, v in enumerate(frame.values) if v != frame.base}
    assert len(keys) <= cap and len(memo.posted) <= cap
    return frame is not None and frame.positions is not None


def run(score, post, initial, k, cap, frames, manual=None):
    original = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, cap)
    assert initial == original
    # Independently mutate the caller's dictionary after construction.
    if initial:
        initial[next(iter(initial))] += 123456
    snapshot = None if initial is None else initial.copy()
    saved = []
    hot = []
    size = 0
    for j, (items, changes) in enumerate(frames):
        previous = changes.copy()
        size += len(items)
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        expected = oracle(values, k)
        if manual is not None:
            assert expected == manual[j]
        got = engine.apply(items, changes)
        assert changes == previous and initial == snapshot
        exact(got, expected)
        saved.append((got, expected))
        hot.append(limits(engine, cap))
    for earlier, expected in saved:
        exact(earlier, expected)
    if initial:
        initial.update(original)
    return size, hot


def hand():
    def score(x, read):
        return read("a") if x < 0 else x * read("b")

    items = (2, -1, 2, 0, 4, -4)
    frames = [(items, {}), (items, {"b": -2}), (items[::-1], {"b": -2})]
    manual = ((4, 0, 1, 2), (1, 5, 3, 0), (0, 4, 2, 3))
    return run(score, lambda v: v // 2, {"a": 7, "b": 3}, 4, 6, frames, manual)[0]


def watched(x, read):
    if x % 5 == 0:
        return x
    if read("gate") < 0:
        return read("idle")
    name = "a" if (read("route") + x) % 2 else "b"
    return x + read(name) * 2 - read(name) + read("bias")


def mixed():
    count = 0
    huge = (1 << 173) + 923
    keys = (-huge, huge, -17, -5, -1, 0, 1, 2, 3, 4, 12, 31, 65)
    initial = {"gate": 1, "idle": -huge, "route": 3, "a": 8, "b": 0, "bias": -4}
    for seed in (1, 2):
        rng = Random(seed)
        for k in (None, 1, 4, 19):
            base = tuple(rng.choice(keys) for _ in range(34))
            frames = []
            state = initial.copy()
            for turn in range(16):
                if k is None and turn in (0, 11):
                    items = ()
                elif turn % 4 == 2:
                    items = base[::-1]
                elif turn % 4 == 3:
                    items = tuple(rng.choice(keys) for _ in range(rng.randint(k or 0, 42)))
                else:
                    items = base
                if turn in (2, 10):
                    updates = {f: rng.choice(keys) for f in initial}
                elif turn in (0, 6, 12):
                    updates = {"gate": state["gate"]}
                elif turn in (3, 5):
                    updates = {"gate": -1 if turn == 3 else 1}
                elif turn == 9:
                    updates = {}
                else:
                    updates = {rng.choice(tuple(state)): rng.choice(keys)}
                state.update(updates)
                frames.append((items, updates))
            for cap in (0, 1, 8, 48):
                empty_changes = [(items, {}) for items, _ in frames]
                count += run(lambda x: x * 7, lambda v: v // 11, None,
                             k, cap, empty_changes)[0]
                count += run(watched, lambda v: v // 9, initial, k, cap, frames)[0]
    count += run(lambda x, read: -x, abs, {}, None, 1,
                 [((), {}), ((7, 7, -2), {}), ((7,), {})])[0]
    return count


def plateau():
    huge = 1 << 198
    order = tuple(i % 80 for i in range(128))
    fields = {str(i): 0 for i in range(160)}
    frames = [
        (order, {}), (order, {"9": huge}), (order, {"17": -huge}),
        (order, {"65": huge}), (order, {"9": huge + 1}),
        (order[::-1], {"17": 0, "65": 0}), (order, {"12": -11}),
        (order, {"12": 0, "25": huge}), (order, {"25": -huge}),
        (order, {str(i): i * 10 for i in range(80)}),
        (order, {str(i): 3 for i in range(80)}),
        (order, {"0": 6}), (order, {"1": 0}), (order, {"2": 9}),
        (order[::-1], {"0": -huge}), (order[3:], {"1": huge}),
        (order, {"3": 40}), (order, {"4": -17}),
    ]
    count = 0
    for k in (None, 1, 58, 124):
        used, active = run(lambda x, read: read(str(x)), lambda v: v // 3,
                           fields, k, 128, frames)
        assert active[:7] == [False, False, False, True, True, True, True]
        assert active[9:11] == [True, False]
        assert active[13:16] == [True, True, False]
        count += used

    # Repeated branch changes while indexed, then a one-frame capacity spill.
    def branch(x, read):
        return read(str(x + 80)) if read(str(x)) else 0

    other = tuple(range(80, 160))
    sequence = [(order, {str(i): 1, str(i + 80): huge - i}) for i in range(7)]
    sequence += [(order, {"0": 0}), (order, {"80": -huge}), (order, {"0": 1}),
                 (other, {str(i): 0 for i in other}), (order, {"3": 0})]
    # Mirror the branch for keys in the second half so every read is valid.
    used, active = run(lambda x, read: branch(x % 80, read), int, fields, 72, 128, sequence)
    assert active[3] and not active[-2]
    count += used

    # A unique order also exercises position zero and a switch to a new base.
    order = tuple(range(96))
    sequence = [(order, {str(i): huge}) for i in range(4)]
    sequence.append((order, {"0": -huge}))
    sequence += [(order, {str(i): 9 for i in range(j, j + 12)}) for j in range(0, 96, 12)]
    sequence.extend([(order, {"0": huge}), (order, {"95": -huge})])
    for k in (None, 87, 96):
        used, active = run(lambda x, read: read(str(x)), int, fields, k, 96, sequence)
        assert all(active[3:])
        count += used
    return count


def exceptions():
    positions = tuple(range(5))
    for v in product((-1, 0, 1), repeat=5):
        outliers = {i for i, x in enumerate(v) if x}
        for k in range(1, 6):
            exact(kernel._exceptions(v, k, positions, 0, outliers), oracle(v, k))
    return 5 * 5 * 3**5


if __name__ == "__main__":
    total = hand() + mixed() + plateau() + exceptions()
    assert total < 80000
    print("All ordered replies, retained state and index checks passed across", total, "items")
