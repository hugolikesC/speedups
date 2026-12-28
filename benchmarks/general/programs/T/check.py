"""Differential checks and public data shape validation."""

from itertools import product

import trial


def validate(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for x in value:
            validate(x, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert value is None or type(value) in (bytes, bool)


def oracle(payload):
    kind, rows, original, edits = payload
    rules = list(original)

    def accepts(row):
        if kind == "machines":
            return all(not (mask & rules[k]) for k, mask in enumerate(row))
        if kind == "exclude":
            return all(row.find(word) == -1 for word in rules)
        x, y = row
        return all((x - a) ** 2 + (y - b) ** 2 <= rr for a, b, rr in rules)

    frames = [bytes(map(accepts, rows))]
    for k, v in edits:
        rules[k] = v
        frames.append(bytes(map(accepts, rows)))
    return tuple(frames)


def compare(payload):
    want = oracle(payload)
    for method in (trial.optimized, trial.strong, trial.direct):
        answer = method(payload)
        assert answer == want, (method.__name__, payload[0])
        assert type(answer) is tuple and all(type(x) is bytes for x in answer)
    return want


def small():
    rows = tuple(product(range(4), repeat=3))
    updates = tuple(product(range(3), range(4)))
    for pair in product(updates, repeat=2):
        compare(("machines", rows, (1, 1, 0), pair))

    # A second blocker changes while the first hides its effect.
    problem = ("exclude", (b"ab", b"b", b"", b"ab"), (b"a", b"x"),
               ((1, b"b"), (0, b"q"), (0, b"r"), (1, b"z"), (0, b"")))
    assert compare(problem)[2] == b"\x00\x00\x01\x00"
    compare(("exclude", (b"same",) * 10, (b"x",), ((0, b"same"), (0, b"x"))))
    compare(("exclude", (), (b"q",), ((0, b"q"),)))
    compare(("delivery", ((3, 4), (4, 4), (-3, 4), (0, 0)), ((0, 0, 25),),
             ((0, (0, 0, 24)), (0, (0, 0, 0)), (0, (0, 0, 25)))))
    compare(("machines", ((), ()), (), ()))
    compare(("delivery", (), (), ()))


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    previous = {}
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for name, payload in cases.items():
            validate(payload)
            answer = compare(payload)
            validate(answer)
            assert len(answer) == len(payload[3]) + 1
            assert max(len(repr(payload)), len(repr(answer))) < 2 ** 20
            assert payload != previous.get(name)
            previous[name] = payload
            saved.append((trial.optimized(payload), answer))
        assert cases == trial.cases(seed)
    small()
    assert all(old == want for old, want in saved)
    print("ok")


if __name__ == "__main__":
    main()
