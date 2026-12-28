"""Small adversarial checks for Last. No fixture inputs are required."""

from itertools import product

from experiment import Last, direct


def branch(version, read):
    if not version:
        return b''
    role = read(version)
    payload = read(role)
    if sum(payload) % 2:
        return read(b'extra') + read(role)
    return payload


def inputs():
    yield b'', {}
    for version, role, stamp, payload in product(
            (b'X', b'Y'), (b'L', b'R'), (b'0', b'1'),
            (b'', b'a', b'b', b'z' * 400)):
        rows = {version: (b'', role), role: (stamp, payload)}
        if sum(payload) % 2:
            rows[b'extra'] = (b'', b'+')
        yield version, rows


def pairs():
    count = 0
    for a, b in product(inputs(), repeat=2):
        engine = Last(branch, pause=0)
        saved = []
        for version, rows in (a, b):
            log = []

            def resolve(key):
                log.append(key)
                return rows[key]  # Only the correct branch's roles exist.

            expected = direct(branch, version, resolve)
            order, log = log, []
            got = engine.apply(version, resolve)
            assert log == order and got == expected
            saved.append((got, expected))
            if engine.entry is not None:
                v, trace, out = engine.entry
                charge = len(v) + len(out) + sum(
                    len(k) + len(s) + len(p) for k, (s, p) in trace)
                assert charge <= engine.budget and len(trace) <= engine.limit
        assert engine.stats["hits"] == int(a == b and engine.entry is not None)
        del engine
        assert all(x == y for x, y in saved)
        count += 1
    print("ordered pairs", count)


def boundaries():
    version, rows = b'X', {b'X': (b'', b'L'), b'L': (b'0', b'b')}
    # One byte for the version, two role names, a stamp, two payloads and output.
    for limit, budget, hits in ((1, 7, 0), (2, 6, 0), (2, 7, 1)):
        engine = Last(branch, limit=limit, budget=budget)
        for _ in range(2):
            assert engine.apply(version, rows.__getitem__) == b'b'
        assert engine.stats["hits"] == hits


def negatives():
    def identity(version, read):
        return read(b'x')

    for pause, hits in ((0, 13), (5, 7)):
        engine = Last(identity, pause=pause)
        for t in range(16):
            payload = bytes([min(2, t)])
            assert engine.apply(b'', lambda role: (b'', payload)) == payload
        assert engine.stats["hits"] == hits
        print("late stability", pause, hits)

    engine = Last(identity)
    for _ in range(48):
        value = bytes(128)
        assert engine.apply(b'', lambda role: (b'', value)) == value
    assert engine.stats["hits"] == 47
    print("cheap identity", dict(engine.stats))


if __name__ == "__main__":
    pairs()
    boundaries()
    negatives()
