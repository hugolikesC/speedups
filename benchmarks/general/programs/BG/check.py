"""Independent oracle and differential checks for the three preview engines."""

from random import Random

import trial


def legal(value, depth=0):
    assert depth <= 12
    kind = type(value)
    if kind is tuple:
        for item in value:
            legal(item, depth + 1)
    elif kind is str:
        assert value.isascii()
    elif kind is int:
        assert value.bit_length() <= 256
    else:
        assert kind in (bool, bytes, type(None))


def replay(tag, initial, data):
    if tag == 'fields':
        quote, escape, column, size = initial
        for c in data:
            if escape:
                size += 1
                escape = False
            elif c == ',' and not quote:
                column += 1
                size = 0
            elif c == '"':
                quote = not quote
            elif c == '\\':
                escape = True
            else:
                size += 1
        return quote, escape, column, size
    if tag == 'stock':
        have, lost = initial
        for x in data:
            if x < -have:
                lost += -x
            else:
                have += x
        return have, lost
    assert tag == 'pixel'
    rgb = initial
    for layer in data:
        a = layer[3]
        rgb = tuple(old + ((color - old) * a + 127) // 255
                    for color, old in zip(layer, rgb))
    return rgb


def oracle(payload):
    tag, initial, live, edits = payload
    out = []
    for at, drop, put, read in edits:
        assert 0 <= at <= at + drop <= len(live)
        live = live[:at] + put + live[at + drop:]
        if read:
            out.append(replay(tag, initial, live))
    return tuple(out), live


def check(payload):
    legal(payload)
    expected = oracle(payload)
    for runner in (trial.direct, trial.strong, trial.optimized):
        got = runner(payload)
        legal(got)
        assert got == expected and repr(got) == repr(expected)
    return got


def edit_histories(seed):
    rng = Random(seed)
    for tag, start, alphabet in (
        ('fields', (False, False, 1, 0), ('a', '"', ',', '\\', 'a')),
        ('stock', (7, 0), (1, 0, 1, -2, -9, 11)),
        ('pixel', (5, 32, 86), ((10, 20, 30, 0), (255, 99, 22, 255),
                               (18, 45, 21, 112), (5, 32, 86, 1))),
    ):
        for n in (0, 1, 23, 24, 25, 67, 135):
            def items(m):
                return tuple(rng.choice(alphabet) for _ in range(m))

            data = items(n)
            changes = [(0, 0, (), True), (0, 0, (), True)]
            size = n
            for _ in range(48):
                pos = rng.randrange(size + 1)
                drop = rng.randrange(size - pos + 1)
                new = items(rng.choice((0, 1, 3, 23, 24, 31)))
                changes.append((pos, drop, new, bool(rng.randrange(2))))
                size += len(new) - drop
            changes.extend(((0, size, (), True), (0, 0, data, False)))
            check((tag, start, data, tuple(changes)))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    held = []
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and cases == trial.cases(seed)
        assert tuple(cases) == ('first', 'second', 'third', 'adverse')
        for payload in cases.values():
            before = repr(payload)
            result = check(payload)
            assert len(before) < 2**20 and len(repr(result)) < 2**20
            held.append((payload, before, result))
        edit_histories(seed)
    assert all(x[0] != y[0] for x, y in zip(held, held[4:]))

    # Duplicate transactions, changing ranks, and a final unobserved deletion.
    job = ('stock', (0, 0), (3, -4, 3),
           ((0, 0, (), True), (0, 0, (2,), True), (1, 1, (), True),
            (0, 3, (), False)))
    assert check(job) == (((6, 4), (4, 0), (5, 4)), ())
    check(('stock', (1, 0), (), ()))
    # Revisit an early state after filling and clearing a long-piece cache.
    body = (2, -3, 1) * 36
    changes = tuple((0, 1, (i,), True) for i in (*range(14), 2, 0, 2))
    check(('stock', (1, 0), (0,) + body, changes))
    for payload, before, result in reversed(held):
        assert repr(payload) == before
        assert trial.optimized(payload) == result == oracle(payload)
    print('ok')


if __name__ == '__main__':
    main()
