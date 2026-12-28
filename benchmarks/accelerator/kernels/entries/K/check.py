"""Small deterministic differential and retention checks. Run without -O."""

from random import Random

import kernel


BIG = (1 << 193) + 39
BASE = {"gate": 0, "a": 12, "b": -1, "c": 4, "extra": 0}


def positions(values, k):
    if k is None:
        return values
    return tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])


def retained(engine, capacity, k):
    # Inspect only this implementation's storage bounds, never the callbacks.
    resident = engine._values.keys()
    assert len(resident) <= capacity
    assert engine._stale <= resident
    assert all(readers <= resident for readers in engine._readers.values())
    assert len(engine._posts) == len(engine._fifo) <= capacity
    assert set(engine._fifo) == engine._posts.keys()
    if engine._items is None:
        assert engine._keys is engine._witness is engine._reply is None
    else:
        assert len(engine._items) <= capacity
        assert set(engine._items) == engine._keys <= resident
        assert len(engine._reply) <= capacity
        if k is not None:
            assert len(engine._witness) == len(engine._items)
            assert positions(engine._witness, k) == engine._reply
    if capacity == 0:
        assert not engine._readers and engine._items is None


def trial(score, post, initial, k, capacity, frames, hand=None):
    original = None if initial is None else dict(initial)
    field = None if initial is None else dict(initial)
    engine = kernel.make(score, post, original, k, capacity)
    assert original == initial
    if original is not None:
        original.clear()  # The processor must own an independent snapshot.

    saved = []
    count = 0
    for number, (items, changes) in enumerate(frames):
        before = tuple(list(items))
        edits = dict(changes)
        if field is None:
            expected = tuple(post(score(x)) for x in items)
        else:
            field.update(edits)
            expected = tuple(post(score(x, field.__getitem__)) for x in items)
        expected = positions(expected, k)
        if hand is not None:
            assert expected == hand[number]

        reply = engine.apply(items, edits)
        assert items == before and edits == changes
        assert original is None or original == {}
        assert type(reply) is tuple and all(type(i) is int for i in reply)
        assert reply == expected, (number, capacity, k, items, reply, expected)
        edits.clear()
        retained(engine, capacity, k)
        saved.append((reply, expected))
        count += len(items)
    del engine
    for reply, expected in saved:
        assert reply == expected
    return count


def hand_checks():
    def dependent(x, read):
        if x < 0:
            return 12
        if x == 0:
            return read("left") if read("gate") == 0 else read("right")
        return x + read("shift")

    state = {"gate": 0, "left": 41, "right": 49, "shift": 0}
    row = (0, 5, -1, 0, 22, 5)
    frames = [(row, delta) for delta in (
        {}, {"gate": 1}, {"left": -300}, {"right": 10}, {"shift": 10},
    )]
    # A switch changes dependencies without changing the projected result.
    full = ((4, 0, 1, 4, 2, 0),) * 3 + ((1, 0, 1, 1, 2, 0), (1, 1, 1, 1, 3, 1))
    ranks = ((0, 3, 4),) * 3 + ((4, 0, 2), (4, 0, 1))
    n = trial(dependent, lambda y: y // 10, state, None, 8, frames, full)
    n += trial(dependent, lambda y: y // 10, state, 3, 8, frames, ranks)

    def lookup(x, read):
        return read("abcd"[x])

    # A change below the cutoff is followed by an exact tie that displaces
    # the later occurrence of key 1.
    row = (0, 1, 2, 3, 1, 2)
    frames = [(row, d) for d in ({}, {"c": 7, "d": -50}, {"c": 8}, {"a": 7})]
    n += trial(lookup, lambda y: y, {"a": 10, "b": 8, "c": 6, "d": -1},
               3, 6, frames, ((0, 1, 4), (0, 1, 4), (0, 1, 2), (1, 2, 4)))
    return n


def plain(x):
    return -x if abs(x) > BIG // 2 else (x * x + 3 * x) % 47 - 23


def watched(x, read):
    if x % 11 == 0:
        return -x
    gate = read("gate")
    if (gate + x) % 3 == 0:
        y = read("a")
        return x + read("a") + (read("b") if y < 0 else read("c"))
    if gate > 0:
        return x // 4 + read("b")
    return read("c") - x % 23


def project(y):
    return y // 5


def randomized(rng, watched_mode, k):
    state = BASE.copy()
    previous = ()
    frames = []
    for t in range(18):
        if k is None and t in (0, 11):
            items = ()
        elif previous and t % 4 in (1, 2):
            items = previous if t % 4 == 1 else previous[::-1]
        else:
            length = rng.choice((k or 1, 9, 14, 21, 32))
            pool = (-BIG, BIG, -2, -1, 0, 1, 2, 3, 8, 15, 27, 41)
            if t % 3:
                items = tuple(rng.choice(pool) for _ in range(length))
            else:
                items = tuple(rng.randrange(-80, 81) for _ in range(length))
        changes = {}
        if watched_mode:
            if t % 6 == 0:
                changes = {f: rng.randint(-17, 17) for f in state}
            elif t % 6 == 1:
                changes = {"gate": state["gate"]}
            elif t % 6 in (2, 3, 5):
                f = rng.choice(tuple(state))
                changes[f] = rng.choice((BIG, -BIG, rng.randint(-9, 9)))
            state.update(changes)
        frames.append((items, changes))
        previous = items
    return frames


def mixed(watched_mode):
    small = (3, -1, 0, 5, 8, 3, 8, 9)
    novel = tuple(range(640))
    dense = tuple(i % 29 - 12 for i in range(795))
    groups = (
        small, small, novel, small, small * 96, small,
        novel + novel[:16], small, dense, small, novel[:191], novel[:191],
        novel[190::-1], small, (4,) * 53,
    )
    edits = ({"gate": 1}, {}, {"a": -5}, {"a": -5}, {"c": BIG},
             {"a": 2, "gate": 0, "b": -BIG}, {"extra": -1})
    return [(row, edits[i % len(edits)] if watched_mode else {})
            for i, row in enumerate(groups)]


def edge_checks():
    count = 0
    # Disjoint, partially overlapping and borrowed keys, including stale
    # entries, unrequested edits, empty frames and equal projected orders.
    rows = (
        (1, 2, 3, 4, 5, 6), (), (0, 1, 2, 3, 4, 5, 6), (1, 2, 3, 4, 5, 6),
        (3, 4, 5, 6, 7, 8), (100, 101, 102), (-2, -1), (4, 4, 4), (100, 102, 101),
    )
    frames = [(row, {"gate": i % 3, "a": -i}) for i, row in enumerate(rows)]
    count += trial(watched, project, BASE, None, 6, frames)
    aliases = [((1, 1, 3, 4, 5), {}), ((11, 21, 13, 14, 15), {}),
               ((5, 1, 3, 3, 1), {}), ((2, 2, 2, 2, 2), {})]
    for k in (None, 1, 3, 5):
        count += trial(lambda x, read: x % 10, project, {}, k, 1 << 100, aliases)
    # Distinct keys and distinct raw scores, with no compression at either stage.
    unique = tuple(BIG + i for i in range(289))
    count += trial(lambda x: -x, lambda y: -y, None, 5, 1, [(unique, {})])
    return count


def main():
    total = hand_checks() + edge_checks()
    for score, state in ((plain, None), (watched, BASE)):
        for seed in (1, 2):
            rng = Random(seed)
            for capacity in (0, 1, 5, 13, 32):
                for k in (None, 1, 4, 8):
                    frames = randomized(rng, state is not None, k)
                    total += trial(score, project, state, k, capacity, frames)
        for capacity in (0, 8, 1024):
            for k in (None, 3):
                total += trial(score, project, state, k, capacity, mixed(state is not None))
    assert total < 80000
    return total


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
