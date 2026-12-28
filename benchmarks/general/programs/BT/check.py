"""Differential, representation and work checks. Run with python3 -B check.py."""

from itertools import product

import trial


def validate(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for x in value:
            validate(x, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def literal(payload):
    kind, rules, timeline, source, edits = payload
    timeline = list(timeline)
    result = []
    for pos, code, key in edits:
        timeline[pos] = code
        if kind == "charge":
            for i in timeline:
                key = max(0, min(255, key + rules[i]))
            result.append(key)
        elif kind == "palette":
            image = list(source)
            for i in timeline:
                lo, hi, shift = rules[i]
                image = [lo + (x - lo + shift) % (hi - lo) if lo <= x < hi else x
                         for x in image]
            result.append(bytes(image))
        else:
            # Work backwards from the terminal to the set of origins.
            incoming = {key}
            for i in reversed(timeline):
                src, dst = rules[i]
                if dst in incoming:
                    incoming.add(src)
                else:
                    incoming.discard(src)
            result.append((len(incoming), min(incoming, default=-1)))
    return tuple(result)


def compositions(payload, tree, expected):
    # Observe calls on the internal 256-byte maps only. The source image
    # remains ordinary bytes, so its final rendering is counted separately.
    calls = 0

    class Table(bytes):
        def translate(self, mapping):
            nonlocal calls
            calls += 1
            return Table(bytes.translate(self, mapping))

    kind, book, live, source, edits, identity = trial._prepare(payload)
    args = kind, list(map(Table, book)), list(map(Table, live)), source, edits, Table(identity)
    answer = trial._tree(*args, []) if tree else trial._cursor(*args)
    assert answer == expected
    return calls


def small():
    specs = (
        ("palette", ((0, 256, 255), (1, 4, 2), (0, 1, 0)), b"\x00\x01\x02\x03\xff"),
        ("transfer", ((0, 255), (255, 1), (1, 0)), None),
        ("charge", (-255, 255, 0), None),
    )
    count = 0
    for kind, rules, source in specs:
        for n in (1, 2, 3, 7, 8, 9, 15, 16, 17, 33):
            initial = tuple(i % 3 for i in range(n))
            for path in product((0, n // 2, n - 1), repeat=2):
                positions = path + (n - 1, 0) * 5 + (0, 0, n // 2)
                edits = tuple((p, i % 3, None if kind == "palette" else (0, 1, 255)[i % 3])
                              for i, p in enumerate(positions))
                job = kind, rules, initial, source, edits
                expected = literal(job)
                for fn in (trial.direct, trial.strong, trial.optimized):
                    assert fn(job) == expected, (fn.__name__, kind, n, path)
                count += 1
            empty = kind, rules, initial, source, ()
            assert trial.direct(empty) == trial.strong(empty) == trial.optimized(empty) == ()
    print(count, "edit histories plus empty streams passed")


def main():
    rotation = ("palette", ((1, 5, 1),), (0,), bytes(range(6)), ((0, 0, None),))
    transfer = ("transfer", ((1, 2), (2, 3), (1, 4)), (0, 1), None,
                ((0, 0, 3), (0, 2, 3)))
    for fn in (trial.direct, trial.strong, trial.optimized):
        assert fn(rotation) == (bytes((0, 2, 3, 4, 1, 5)),)
        assert fn(transfer) == ((3, 1), (2, 2))
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    old, previous = [], {}
    print("seed job stages edits direct_steps tree_compositions cursor_compositions")
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for name, payload in cases.items():
            assert payload != previous.get(name)
            validate(payload)
            result = trial.direct(payload)
            validate(result)
            assert max(len(repr(payload)), len(repr(result))) < 2**20
            assert len(result) == len(payload[4])
            a, b = trial.strong(payload), trial.optimized(payload)
            validate(a)
            validate(b)
            assert a == result == b
            if payload[0] != "palette":
                assert literal(payload) == result
            n, q = len(payload[2]), len(result)
            print(seed, name, n, q, n * q, compositions(payload, True, result),
                  compositions(payload, False, result))
            old.append((result, a, b))
        assert cases == trial.cases(seed)
        previous = cases
    small()
    assert all(a == b == c for a, b, c in old)


if __name__ == "__main__":
    main()
