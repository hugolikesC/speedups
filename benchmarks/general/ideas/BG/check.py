"""Small exhaustive, adversarial and seeded checks against a tuple oracle."""

from random import Random

from experiment import Work, _layout, aligned, cases, choose, coalesced, direct


def block_count(data, queue, seed, step):
    """Independent prediction via full per-slot replay at each block."""
    pieces, q = _layout(data, queue, Work())
    states = [seed] * q
    calls = 0
    for src, lo, hi, born, dead in pieces:
        stop = q if dead is None else dead
        width = 1
        while lo < hi:
            end = min(lo + width, hi)
            calls += len(set(states[born:stop])) * (end - lo)
            for t in range(born, stop):
                for i in range(lo, end):
                    states[t] = step(states[t], src[i])
            lo, width = end, width * 4
    return calls


def check(data, queue, seed, step):
    live = data
    expected = []
    visits = 0
    for pos, drop, put, read in queue:
        assert 0 <= pos <= pos + drop <= len(live)
        live = live[:pos] + put + live[pos + drop:]
        if read:
            state = seed
            for item in live:
                state = step(state, item)
            expected.append(state)
            visits += len(live)
    result = (tuple(expected), live)

    def counted(state, item):
        nonlocal calls
        calls += 1
        return step(state, item)

    methods = (direct, aligned, coalesced)
    assert choose(data, queue) in methods
    for method in methods:
        calls = 0
        w = Work()
        assert method(data, queue, seed, counted, w) == result
        assert calls == w.calls <= visits
        assert w.peak <= w.stores <= w.probes
        assert w.late_saved <= visits - calls
        if method is coalesced:
            assert calls == block_count(data, queue, seed, step)
    return result


def splices(n):
    for pos in range(n + 1):
        for drop in range(n - pos + 1):
            for put in ((), (0,), (1, 0)):
                for read in (False, True):
                    yield pos, drop, put, read


def main():
    def arithmetic(s, x):
        return s + 1 if x == 'A' else 2 * s

    # The deletion is relative to the new sequence. The final edit is hidden.
    edits = ((0, 0, (), True), (0, 0, ('A',), True), (1, 1, (), True),
             (0, 0, ('B',), False), (0, 1, (), True), (0, 1, (), False))
    assert check(tuple('ABA'), edits, 0, arithmetic) == ((3, 5, 3, 3), ('B', 'A'))

    def trace(s, x):
        return s + (x,)

    # Repeated tombstones at one rank, an empty version, then an unread tail.
    burst = ((1, 0, (7, 7), False), (1, 2, (), False)) * 36
    check((1, 1), ((0, 0, (), True),) + burst +
          ((2, 0, (), True), (0, 2, (), True), (0, 0, (3,), False)), (), trace)

    for data in ((), (0,), (0, 1), (1, 1)):
        check(data, (), (), trace)
        for one in splices(len(data)):
            for two in splices(len(data) + len(one[2]) - one[1]):
                check(data, (one, two), (), trace)

    # None can be a valid result. Negative integers also exercise tied hashes.
    def collapse(s, x):
        return None if x == 0 else -1 - ((x + (s or 0)) % 2)

    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(80):
            data = tuple(rng.randrange(4) for _ in range(12))
            n = len(data)
            queue = []
            for _ in range(28):
                pos = rng.randrange(n + 1)
                drop = rng.randrange(min(n - pos, 5) + 1)
                put = tuple(rng.randrange(4) for _ in range(rng.randrange(5)))
                queue.append((pos, drop, put, bool(rng.randrange(2))))
                n += len(put) - drop
            check(data, tuple(queue), (), trace)
            check(data, tuple(queue), None, collapse)

    for _, data, queue, seed, step in cases():
        check(data, queue, seed, step)
    print('ok')


if __name__ == '__main__':
    main()
