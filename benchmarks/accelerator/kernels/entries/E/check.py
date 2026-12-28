"""Small deterministic differential checks for the online batch kernel."""

from itertools import product
from random import Random

import kernel


BIG = (1 << 260) + 29


def _limits(engine, cap):
    assert len(engine.table) <= cap and len(engine.posts) <= cap
    for bucket in engine.users.values():
        assert bucket <= engine.table.keys()
    if engine.exclusive:
        assert engine.panel is not None
        assert len(engine.panel) == len(engine.table) == len(set(engine.panel))
    if engine.panel is None:
        assert engine.values is None and engine.ranked is None
    else:
        assert len(engine.panel) == len(engine.values) <= cap
        assert tuple(map(engine.table.__getitem__, engine.panel)) == engine.values
        assert None not in engine.values
        if engine.ranked is not None:
            assert len(engine.ranked) == engine.k <= len(engine.panel)
            order = sorted(range(len(engine.panel)), key=lambda i: (-engine.values[i], i))
            assert engine.ranked == tuple(order[:engine.k])


def _compare(score, post, initial, k, cap, frames):
    state = None if initial is None else initial.copy()
    caller = None if state is None else state.copy()
    engine = kernel.make(score, post, caller, k, cap)
    assert caller == state
    if caller is not None:
        caller.clear()  # The kernel must have taken its own copy.
    saved = []
    original = tuple((tuple(list(xs)), changes.copy()) for xs, changes in frames)
    for xs, changes in frames:
        if state is None:
            values = tuple(post(score(x)) for x in xs)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in xs)
        expected = values
        if k is not None:
            assert 1 <= k <= len(xs)
            expected = tuple(sorted(range(len(xs)), key=lambda j: (-values[j], j))[:k])
        got = engine.apply(xs, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == expected, (k, cap, len(saved), got[:16], expected[:16])
        saved.append((got, expected))
        _limits(engine, cap)
        assert engine.fields == state
    assert tuple(frames) == original and (caller is None or not caller)
    assert all(old == expected for old, expected in saved)
    return sum(len(xs) for xs, _ in frames)


def _hand():
    def score(x, read):
        return x if x < 0 else x + read("right" if read("switch") else "left")

    fields = {"switch": 0, "left": 0, "right": 10}
    items = (0, 3, 0, -1, 2)
    for k, first, second in ((None, (0, 1, 0, -1, 1), (-2, -1, -2, -1, -1)),
                             (3, (1, 4, 0), (1, 3, 4))):
        engine = kernel.make(score, lambda x: x // 2, fields, k, 5)
        saved = engine.apply(items, {})
        assert saved == first
        assert engine.apply(items, {"switch": 1, "right": -4}) == second
        assert engine.apply(items, {"left": 100}) == second
        assert engine.apply(items, {"right": 2}) == ((1, 2, 1, -1, 2) if k is None else first)
        assert saved == first
    return 40


def _plain(x):
    return x * 3 - x // 5


def _watched(x, read):
    if x % 7 == 0:
        return -x
    if read("gate") <= 0:
        return read("gate") - x
    name = "a" if (x + read("route")) % 2 else "b"
    v = read(name)
    factor = read("scale") if v % 3 else 1
    return (x + v) * factor + read(name)


def _post(x):
    if x % 8 == 0:
        return BIG
    if x % 8 == 1:
        return -BIG
    return x % 11 // 2 - 2


def _random_frames(rng, initial, k):
    pool = (-BIG, BIG, 0, 1, 3, -1, 2, 12, -2, -5, 9, 24)
    short = tuple(rng.choices(pool, k=8))
    dense = tuple(rng.choices(pool[:7], k=79))
    rare = tuple(rng.sample(range(-500, 500), 83))
    motif = tuple(rng.choices(pool, k=5))
    rotated = short[3:] + short[:3]
    batches = (
        short[:k or 0], short, short, dense, short, rare, rotated,
        dense[::-1], rotated, short[:k or 0], motif * 10 + motif[:3],
        (rng.choice(pool),) * 17, rare[::-1], tuple(rng.choices(pool, k=37)), short,
    )
    db = initial.copy() if initial is not None else {}
    frames = []
    for j, xs in enumerate(batches):
        changes = {}
        if db:
            if j in (1, 2, 8):
                changes["gate"] = db["gate"]
            elif j in (5, 9):
                changes = {f: rng.choice(pool) for f in db}
            elif j in (3, 10, 11, 13):
                changes[rng.choice(tuple(db))] = rng.choice(pool)
            elif j == 12:
                changes = {"gate": 1, "route": db["route"] + 1}
            db.update(changes)
        frames.append((xs, changes))
    return frames


def _proof_cases():
    def top(xs, k):
        return tuple(sorted(range(len(xs)), key=lambda j: (-xs[j], j))[:k])

    total = accepted = declined = 0
    for a, b, c, d, x in product((-2, 0, 1), repeat=5):
        old = (a, b, -3, -3, -3, -3, -3, c, d)
        for match, new in (((0, 1, 8), (x,) + old[:-1]), ((1, 0, 8), old[1:] + (x,))):
            repair = kernel._shifted_top(old, top(old, 2), match, new)
            if repair is None:
                declined += 1
            else:
                assert repair == top(new, 2)
                accepted += 1
            total += len(new)
    assert accepted and declined
    for motif in product((-1, 0, 2), repeat=3):
        tiled = motif * 2 + motif[:2]
        runs = motif[:1] * 3 + motif[1:2] * 2 + motif[-1:] * 3
        for k in range(1, 9):
            assert kernel._period_top(motif, len(tiled), k) == top(tiled, k)
            assert kernel._run_top(motif, (3, 2, 3), k) == top(runs, k)
            total += len(tiled) + len(runs)
    return total


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    total = _hand() + _proof_cases()
    fields = {"gate": 1, "route": 0, "a": BIG, "b": -3, "scale": -7}
    for seed, score, initial in ((1, _plain, None), (2, _watched, fields)):
        rng = Random(seed)
        for cap in (0, 1, 9, 64, 256):
            for k in (None, 1, 5):
                total += _compare(score, _post, initial, k, cap,
                                  _random_frames(rng, initial, k))

    # Exact overlaps in both directions, then a mismatch inside the candidate.
    base = tuple(range(67))
    shifted = base[9:] + tuple(range(101, 110))
    inner = base[4:-5]
    surround = (-91, -92) + inner + (-93, -94, -95)
    broken = surround[:22] + (BIG,) + surround[23:]
    frames = [(xs, {}) for xs in (base, shifted, base, inner, surround, broken, broken)]
    frames += [(broken, {"route": 1}), (broken, {"b": -BIG}), (base, {"a": -1})]
    for k in (None, 3, 53):
        total += _compare(_watched, _post, fields, k, 67, frames)

    # Sliding across a tied cutoff, with a returning edge key and a new key.
    # Test both a successful certificate and a missing winner needing fallback.
    window = tuple(range(64))
    for edge in ((64, 65), (-1, -2), (62, 66)):
        right = edge + window[:-2]
        left = window[2:] + edge
        total += _compare(lambda x: x, lambda x: x // 4, None, 3, 64,
                          [(xs, {}) for xs in (window, right, window, left, window)])

    # Equal final scores spanning multiple residues or nonadjacent runs.
    runs = (7,) * 27 + (3,) * 19 + (-10,) * 21 + (6,) * 26
    motif = (6, 6, 3, 7, -10, 5, 4)
    tiled = motif * 13 + motif[:2]
    fragmented = (1, 1) + tuple(range(89)) + (-7, -7)
    for k in (None, 1, 2, 6, 25, 93):
        total += _compare(lambda x, read: x, lambda x: x // 2, {}, k, 7,
                          [(xs, {}) for xs in (runs, tiled, fragmented, tiled, runs)])
    total += _compare(_plain, lambda x: 5, None, 89, 0, [(tiled, {}), (runs, {})])

    # A final partial block and a single late mismatch past the probes.
    long = motif * 586 + motif[:1]
    changed = long[:-3] + (BIG,) + long[-2:]
    total += _compare(_plain, lambda x: x, None, 21, 9,
                      [(long, {}), (changed, {})])
    total += _compare(_plain, _post, None, 23, 1, [((8,) * 4097 + (-9,) * 19, {})])
    total += _compare(_watched, _post, fields, None, 1,
                      [((BIG,), {}), ((), {"gate": 0}), ((BIG,), {}), ((), {})])
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
