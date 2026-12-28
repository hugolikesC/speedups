"""Small independent oracle and regressions for the source certificates."""

from itertools import product

from experiment import MODES, Pipeline


def _key(i, read):
    if i == 0:
        slot = 1 if read(0, 0) else 2
        return read(slot, 0), read(slot, 1)
    if i == 1:
        return read(1, read(2)), read(0, 1)
    return read(0), read(2 if read(1, 0) else 1)


def _oracle(x):
    a, b, c = x
    v = b if a < 0 else c
    keys = ((v < 0, v < 1), (b < c, a < 1), (a, c if b < 0 else b))
    return tuple((key, i, i + 1) for i, key in enumerate(keys))


def _invariant(engine):
    if not engine.gated:
        return
    for s, (lo, hi) in enumerate(engine.limit):
        x = engine.x[s]
        assert (lo is None or lo <= x) and (hi is None or x <= hi)
        for a, b in engine.users[s].values():
            assert a is None or (lo is not None and a <= lo)
            assert b is None or (hi is not None and hi <= b)


def exhaustive():
    steps = (lambda i, key: (key, i), lambda i, pair: pair + (i + 1,))
    vectors = list(product((-1, 0, 1), repeat=3))
    for start in vectors:
        engines = [Pipeline(start, 3, _key, steps, mode) for mode in MODES]
        saved = [p.answer for p in engines]
        for target in vectors:
            for new, order in ((target, (2, 1, 0)), (start, (0, 1, 2))):
                updates = [(s, new[s]) for s in order]
                for p in engines:
                    assert p.apply(updates) == _oracle(new), (start, new, p.mode)
                    _invariant(p)
        assert all(answer == _oracle(start) for answer in saved)


def stale_limit():
    def conditional(i, read):
        if i:
            return read(1, 10)
        return read(1 if read(0, 1) else 2, 5)

    p = Pipeline([0, 1, 7], 2, conditional, ())
    old = p.answer
    assert p.apply([]) == (True, True)
    # Switch to another source in the same batch that gives it the same key.
    assert p.apply([(0, 1), (2, 2)]) == old
    assert p.work.roots == 1
    before = p.work.visits
    assert p.apply([(1, 7)]) == old  # Leaves a stale limit, no active edge fails.
    assert p.work.visits == before + 1 and p.work.roots == 1
    assert p.apply([(1, 8)]) == old
    assert p.work.visits == before + 1
    assert p.apply([(2, 5)]) == (False, True)
    del p
    assert old == (True, True)


def decline():
    # Exercise both fallback decisions in succession.
    p = Pipeline([0], 3, lambda i, r: r(0, i + 1), (), "auto")
    for x in (1, 2, 3, 0, 3, 1):
        assert p.apply([(0, x)]) == tuple(x < i + 1 for i in range(3))
    assert p.mode == "direct" and p.work.probes == 2 and p.work.drops == 3


if __name__ == "__main__":
    exhaustive()
    stale_limit()
    decline()
    print("ok")
