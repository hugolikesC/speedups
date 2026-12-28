"""Independent references for all streams, including controls and cache limits."""

from itertools import groupby, product
from random import Random

import trial


def oracle(tag, data):
    if tag == "queue":
        arrival = free = total = 0
        for code in data:
            gap, service = divmod(code, 16)
            arrival += gap
            start = max(arrival, free)
            total += start - arrival
            free = start + service + 1
        return total, free - arrival
    if tag == "wrap":
        paragraphs = data.split(b"\0")
        breaks = len(paragraphs) - 1
        for words in paragraphs:
            line = []
            for width in words:
                if line and sum(line) + len(line) + width > 72:
                    breaks += 1
                    line.clear()
                line.append(width)
        return breaks, sum(line) + max(0, len(line) - 1)
    out = bytearray()
    for color, pixels in groupby(data):
        runs, tail = divmod(len(tuple(pixels)), 255)
        out.extend(bytes((255, color)) * runs)
        if tail:
            out.extend((tail, color))
    return bytes(out)


def plain(value, depth=0):
    if type(value) is tuple:
        return depth < 12 and all(plain(v, depth + 1) for v in value)
    return (type(value) in (bytes, bool) or value is None or
            (type(value) is int and value.bit_length() <= 256) or
            (type(value) is str and value.isascii()))


def verify(payload):
    tag, streams = payload
    expected = tuple(oracle(tag, s) for s in streams)
    for fn in (trial.direct, trial.strong, trial.optimized):
        result = fn(payload)
        assert result == expected and plain(result), (fn.__name__, tag)
        assert len(repr(result)) < 1 << 20
    return result, expected


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    first, second = trial.cases(1), trial.cases(2)
    for seed, cases in ((1, first), (2, second)):
        assert list(cases) == ["first", "second", "third", "adverse"]
        assert cases == trial.cases(seed)
        for name, payload in cases.items():
            assert first[name] != second[name]
            assert plain(payload) and len(repr(payload)) < 1 << 20
            saved.append(verify(payload))
        draw = Random(seed).random
        noisy = bytes(int(draw() * 256) for _ in range(8200))
        for tag in ("queue", "wrap", "pack"):
            verify((tag, (noisy, noisy[:48], noisy[1:], noisy)))

    tiny = tuple(bytes(p) for n in range(5)
                 for p in product((0, 1, 36, 72, 255), repeat=n))
    edges = (b"", b"\0" * 23, b"\x01" * 24, b"\x01" * 25,
             b"\xff" * 254, b"\xff" * 255, b"\xff" * 256, b"\xff" * 511,
             bytes(range(256)), bytes(range(255, -1, -1)))
    for tag in ("queue", "wrap", "pack"):
        for streams in ((), tiny, edges, (b"",) * 3, (edges[-1],) * 4,
                        (b"abc", b"abcd", b"abcde", b"abc"),
                        (b"a" * 24 + b"b" * 48, b"c" * 24 + b"b" * 48)):
            verify((tag, streams))
    assert all(answer == expected for answer, expected in saved)
    print("Passed both seeds, exhaustive short streams, boundaries and cache saturation.")


if __name__ == "__main__":
    main()
