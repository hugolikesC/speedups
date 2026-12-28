"""Differential and contract checks for trial.py."""

from struct import pack

import trial


METHODS = (trial.direct, trial.strong, trial.optimized)


def reference(payload):
    kind, settings, data = payload
    result = bytearray()
    if kind == "rgb":
        for code in data:
            color = settings[code]
            result.extend((color >> 16, (color >> 8) & 255, color & 255))
    elif kind == "octal":
        for code in data:
            result.extend((92, 48 + (code >> 6), 48 + ((code >> 3) & 7),
                           48 + (code & 7)))
    elif kind == "sensor":
        zero, gain = settings
        for code in data:
            result.extend(pack("<h", code * gain - zero * gain))
    elif kind == "varint":
        for code in data:
            while code >= 128:
                result.append(128 | (code & 127))
                code >>= 7
            result.append(code)
    else:
        raise AssertionError(kind)
    return bytes(result)


def valid(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for part in value:
            valid(part, depth + 1)
    elif type(value) is int:
        assert value.bit_length() <= 256
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) in (bytes, bool) or value is None


def check(payload, saved):
    valid(payload)
    want = reference(payload)
    assert max(len(repr(payload)), len(repr(want))) < 2**20
    for method in METHODS:
        got = method(payload)
        assert type(got) is bytes and got == want
        saved.append((got, want))


def main():
    names = trial.label()
    assert type(names) is tuple and len(set(names)) == len(names) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)

    saved = []
    first = trial.cases(1)
    second = trial.cases(2)
    assert all(first[key] != second[key] for key in first)
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            check(payload, saved)
        assert jobs == trial.cases(seed)

    palette = tuple(i * 0x010101 for i in range(256))
    formats = (("rgb", palette), ("octal", None), ("sensor", (0, 128)),
               ("sensor", (255, 128)), ("sensor", (127, 1)), ("varint", None))
    for size in (0, 1, 2, 255, 256, 257, 513):
        data = bytes((255 - i) & 255 for i in range(size))
        for kind, settings in formats:
            check((kind, settings, data), saved)
    check(("varint", None, bytes((127, 128, 0, 255)) * 100), saved)
    check(("sensor", (128, 64), b"\xff" * 1025), saved)

    # Test the generic helper with unseen widths and mixed lengths whose
    # average equals the first row's width.
    data = bytes(range(256)) * 2
    for width in (1, 5, 9):
        rows = tuple(bytes((i,)) * width for i in range(256))
        assert trial._expand(rows, data) == b"".join(rows) * 2
    rows = (b"ab", b"c", b"def") + (b"gh",) * 253
    assert trial._expand(rows, data) == b"".join(rows) * 2
    assert all(answer == want for answer, want in reversed(saved))
    print("All checks passed for", len(saved), "ordered replies.")


if __name__ == "__main__":
    main()
