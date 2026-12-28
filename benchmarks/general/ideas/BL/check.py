"""Differential checks for order, dependence on action state, and edits."""

from random import Random

from experiment import Counts, Program, direct


def _probe(bits, key):
    return bool(bits & (1 << key))


def _step(state, action, pos):
    # Composition in the opposite order generally changes both result and stop.
    x = (state * action[0] + action[1] + pos) % 101
    return x, action[2] and x % 3 == 1


def _compare(rows, engines, record, start):
    args = record, _probe, _step, start
    expected = direct(rows, *args, Counts())
    for engine in engines:
        actual = engine.apply(*args)
        assert actual == expected, (record, start, expected, actual)
    return actual


def _fixed():
    a = ((0, 0, 1), (2, 1, False))
    b = ((), (3, 4, False))
    stop = ((1,), (1, 0, True))
    rows = (a, b, a, stop, ((2,), (4, 1, False)))
    engines = [Program(rows, Counts(), mode) for mode in (True, False)]
    saved = []
    for start in range(4):
        for record in (*range(8), *reversed(range(8))):
            saved.append(_compare(rows, engines, record, start))
    # Warm suffix hints must never cause a read beyond a stopping action.
    for engine in engines:
        read = []

        def traced(record, key):
            read.append(key)
            return _probe(record, key)

        for start in range(3):
            read.clear()
            _, trace, end = engine.apply(7, traced, _step, start)
            if end == 3:
                assert 2 not in read
                assert tuple(item[1] for item in trace) == (a[1], b[1], a[1], stop[1])
                break
        else:
            raise AssertionError('missing stop')
    del engines, engine
    assert saved[7] == direct(rows, 7, _probe, _step, 0, Counts())


def _edits(seed):
    rng = Random(seed)

    def rule():
        return (tuple(rng.randrange(6) for _ in range(rng.randrange(6))),
                (rng.randrange(1, 6), rng.randrange(7), rng.randrange(7) == 0))

    pool = tuple(rule() for _ in range(20))
    rows = ()
    engines = [Program(rows, Counts(), mode) for mode in (True, False)]
    _compare(rows, engines, 0, 0)
    for t in range(120):
        if t % 20 == 0:
            pos, count, add = 0, len(rows), 97
        elif t % 20 == 19:
            pos, count, add = 0, len(rows), 0
        else:
            pos = rng.choice((0, len(rows), min(32, len(rows)), rng.randrange(len(rows)+1)))
            count = rng.randrange(min(len(rows) - pos, 35) + 1)
            add = rng.randrange(12)
        insert = tuple(rng.choice(pool) for _ in range(add))
        rows = rows[:pos] + insert + rows[pos+count:]
        for engine in engines:
            engine.splice(pos, count, insert)
        for bits in (0, 1, 2, 4, rng.randrange(64), 63, 0):
            _compare(rows, engines, bits, t)


def _overlap():
    # Shared failures, eviction on a subset, then replacement and a split.
    a = ((0, 1, 2), (2, 1, False))
    b = ((0, 1, 3), (3, 4, False))
    c = ((1, 1), (1, 8, False))
    rows = (a, b) * 32
    engines = [Program(rows, Counts(), mode) for mode in (True, False)]
    for edit in (None, (2, 1, (c,)), (0, 0, (c,)), (31, 4, (b, a, b))):
        if edit:
            pos, count, add = edit
            rows = rows[:pos] + add + rows[pos+count:]
            for engine in engines:
                engine.splice(*edit)
        for bits in (14, 14, 13, 11, 14, 7, 13, 14, 15):
            _compare(rows, engines, bits, 0)


if __name__ == '__main__':
    _fixed()
    _overlap()
    _edits(1)
    _edits(2)
    print('ok')
