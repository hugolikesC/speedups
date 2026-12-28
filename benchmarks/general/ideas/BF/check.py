"""Bounded structural checks and differential splice tests."""

from random import Random

from experiment import Replay, direct, retained, stock


def gate(on, action):
    if action == "+":
        return True, ()
    if action == "-":
        return False, ()
    if action == "!" and on:
        return False, ("open", "open", "close")
    return on, ()


def check_order():
    events = [(1, "open"), (1, "open"), (1, "close")]
    assert direct("+!!", False, gate) == (False, events)
    assert direct("!+!", False, gate) == (False, [(2, e) for _, e in events])
    # A common exit state does not establish a common log.
    pair = Replay(list("!+"), gate, size=1, guard=False)
    assert pair.run(False) == (True, [])
    assert pair.run(True) == (True, [(0, e) for _, e in events])

    seq = list("." * 61 + "+!!" + "." * 64)
    replay = Replay(seq, gate, size=4)
    saved = replay.run(False)
    replay.splice(0, 0, ["."] * 7)
    shifted = replay.run(False)
    assert replay.m.skipped >= 64
    assert shifted == (False, [(69, e) for _, e in events])
    shifted[1].clear()
    assert replay.run(False) == direct(["."] * 7 + seq, False, gate)
    replay.splice(68, 3, list("!+!"))
    assert replay.run(False) == (False, [(70, e) for _, e in events])
    replay.splice(0, len(seq) + 7, [])
    assert replay.run(True) == (True, [])
    del replay
    assert saved == (False, [(62, e) for _, e in events])

    # A repeated query can use the root even after two full misses.
    drift = Replay([1] * 256, stock)
    drift.run(0)
    drift.splice(0, 0, [1])
    assert drift.run(0) == drift.run(0) == (257, [])
    assert drift.m.skipped == 257


def validate(t, size, flat, root=True):
    if not t:
        assert root
        return
    if t.block is not None:
        assert t.h == 1 and t.n == len(t.block) and 0 < t.n <= 2 * size
        assert root or t.n >= size
        flat.extend(t.block)
    else:
        assert t.n == t.l.n + t.r.n
        assert abs(t.l.h - t.r.h) <= 1 and t.h == 1 + max(t.l.h, t.r.h)
        validate(t.l, size, flat, False)
        validate(t.r, size, flat, False)


def stress(seed, size, guard):
    rng = Random(seed)
    seen = 0

    def observed(state, action):
        nonlocal seen
        seen += 1
        return gate(state, action)

    flat = []
    engine = Replay(flat, observed, size=size, guard=guard)
    steps = 0
    for j in range(300):
        n = len(flat)
        at = rng.randrange(n + 1) if j % 3 else (0 if j % 2 else n)
        remove = rng.randrange(min(n - at, 2 * size) + 1)
        insert = rng.choices("...++-!!", k=rng.randrange(2 * size + 1))
        if j % 67 == 0:
            at, remove, insert = 0, n, []
        elif j % 19 == 0:
            at, remove = n // 5, n * 3 // 5
        flat[at:at + remove] = insert
        engine.splice(at, remove, insert)
        insert.clear()
        check = []
        validate(engine.root, size, check)
        assert flat == check
        if j % 7 == 3:  # Multiple splices before the next replay.
            continue
        state = rng.choice((True, False))
        result = engine.run(state)
        assert result == direct(flat, state, gate)
        steps += len(flat)
        assert seen == engine.m.calls and steps == seen + engine.m.skipped
        nodes, memos, logs, forks = retained(engine.root)
        assert memos <= nodes <= 2 * len(flat)
        assert logs <= 3 * len(flat) and forks <= memos


if __name__ == "__main__":
    check_order()
    for seed in (1, 2):
        for size in (1, 3, 16):
            for guard in (False, True):
                stress(seed, size, guard)
    print("Order, offsets, AVL invariants and 3600 splices passed.")
