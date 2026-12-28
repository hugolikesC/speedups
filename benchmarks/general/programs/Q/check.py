"""Independent recomputation and input-contract checks. Run with python3 -B."""

from ast import literal_eval
from random import Random

import trial


def reference(payload):
    kind, groups, original, edits = payload
    table = list(original)

    def reply():
        values = [sum(table[code] for code in group) for group in groups]
        if kind == "image":
            pixels = []
            for g, s in zip(groups, values):
                whole, remainder = divmod(s, len(g))
                pixels.append(whole + (2 * remainder >= len(g)))
            return bytes(pixels)
        if kind == "archive":
            offsets = [0]
            for size in values:
                end = offsets[-1] + 8 + size
                offsets.append(end + (-end) % 16)
            return tuple(offsets)
        assert kind == "services"
        order = sorted(range(len(groups)), key=lambda i: (-values[i], i))
        return tuple((i, values[i]) for i in order)

    answers = [reply()]
    for code, value in edits:
        table[code] = value
        answers.append(reply())
    return tuple(answers)


def contract(obj, depth=0):
    assert depth <= 12
    t = type(obj)
    if t is tuple:
        for part in obj:
            contract(part, depth + 1)
    elif t is str:
        assert obj.isascii()
    elif t is int:
        assert obj.bit_length() <= 256
    else:
        assert t in (bytes, type(None), bool)


def verify(payload, prefixes=False):
    before = repr(payload)
    assert len(before) < 1024**2 and literal_eval(before) == payload
    contract(payload)
    expected = reference(payload)
    for fn in (trial.direct, trial.strong, trial.optimized):
        result = fn(payload)
        assert result == expected and repr(result) == repr(expected), fn.__name__
        contract(result)
        assert len(repr(result)) < 1024**2
        if prefixes:
            for stop in (0, 1, 7, 31, 32, 33, len(payload[-1])):
                partial = payload[:-1] + (payload[-1][:stop],)
                assert fn(partial) == expected[:stop+1]
        assert result == expected and repr(payload) == before
    return expected


def examples():
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    previous = {}
    print("seed case       bytes  true_changes  distinct  raw_passes  hist_builds  changed_replies")
    for seed in (1, 2):
        examples = trial.cases(seed)
        assert type(examples) is dict and examples == trial.cases(seed)
        assert tuple(examples) == ("first", "second", "third", "adverse")
        for name, payload in examples.items():
            expected = verify(payload, prefixes=True)
            _, groups, table, edits = payload
            assert name not in previous or previous[name] != expected
            previous[name] = expected
            current, touched = list(table), set()
            for code, value in edits:
                assert current[code] != value
                current[code] = value
                touched.add(code)
            changed = sum(a != b for a, b in zip(expected, expected[1:]))
            passes = min(len(touched), trial.SCAN_LIMIT)
            builds = int(len(touched) > trial.SCAN_LIMIT)
            print(f"{seed:4} {name:8} {sum(map(len, groups)):7} {len(edits):13}"
                  f" {len(touched):9} {passes:11} {builds:12} {changed:16}")


def corners():
    grayscale = bytes(range(256))
    # Half-up rounding, an empty column, a repeated write and a restoration.
    view = ("image", (b"\x00\x01", b"\xff\xfe"), grayscale,
            ((0, 2), (10, 11), (0, 2), (0, 0)))
    assert verify(view) == (b"\x01\xff", b"\x02\xff", b"\x02\xff",
                            b"\x02\xff", b"\x01\xff")
    table = bytes([1]) * 256
    blocks = ("archive", (b"a"*8, b"b"*9, b""), table, ((97, 2),))
    assert verify(blocks) == ((0, 16, 48, 64), (0, 32, 64, 80))
    tied = ("services", (b"ab", b"bc", b"ca"), bytes(256), ((99, 1), (97, 1)))
    assert verify(tied)[-1] == ((2, 2), (0, 1), (1, 1))
    for kind, initial in (("image", grayscale), ("archive", table), ("services", bytes(256))):
        verify((kind, (), initial, ()))
        verify((kind, (), initial, ((0, 1),)))
    # Force promotion exactly once, including absent keys and reuse after it.
    edits = tuple((i, 1) for i in range(256)) + tuple((i, 0) for i in reversed(range(256)))
    verify(("services", (bytes(range(256)), b"\x00\xff", b""), bytes(256), edits),
           prefixes=True)


def random_cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in ("image", "services", "archive"):
        def value():
            if kind == "services":
                return pick(2)
            if kind == "archive":
                return 1 + pick(255)
            return pick(256)

        for i in range(12):
            groups = tuple(bytes(pick(256) for _ in range(1 + pick(52)))
                           for _ in range(1 + pick(5)))
            initial = bytes(value() for _ in range(256))
            keys = (0, 255, pick(256)) if i % 2 else tuple(range(256))
            edits = tuple((keys[pick(len(keys))], value()) for _ in range(pick(145)))
            verify((kind, groups, initial, edits))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    corners()
    for seed in (1, 2):
        random_cases(seed)
    examples()
    print("All ordered snapshots, prefixes and differential checks passed.")
