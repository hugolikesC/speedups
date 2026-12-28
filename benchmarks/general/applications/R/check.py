"""Check archive landmarks against an independent list of all literal tags."""

from itertools import product
from random import Random
import re

from workload import cases, merge, scan, special


def reference(data):
    starts, ends = [], []
    for match in re.finditer(rb"</?title>", data):
        positions = starts if match[0] == b"<title>" else ends
        positions.append(match.start())
    first = starts[0] if starts else -1
    last = ends[-1] if ends else -1
    forward = next((i for i in ends if 0 <= first < i), -1)
    backward = next((i for i in reversed(starts) if i < last), -1)
    return (len(data), data[:7], data[-7:],
            (first, ends[0] if ends else -1, forward),
            (last, starts[-1] if starts else -1, backward))


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected


def verify(data, splits):
    want = reference(data)
    exact(scan(data), want)
    assert len(repr(want)) <= 8192
    for cut in splits:
        exact(merge(scan(data[:cut]), scan(data[cut:])), want)
    # One-byte middle chunks can split the same marker twice.
    i = len(data) // 2
    a, b, c = scan(data[:i]), scan(data[i:i+1]), scan(data[i+1:])
    exact(merge(merge(a, b), c), want)
    exact(merge(a, merge(b, c)), want)
    return want


def small():
    yield b""
    yield bytes(range(256))
    yield b"\0</title><title>\xff</title>tail<title>\x80"
    yield b"<tit<title><title></title></title></tit"
    yield b"untagged <Title>text</TITLE> in a page"
    for n in range(1, 6):
        for pieces in product((b"<title>", b"</title>"), repeat=n):
            yield b"".join(pieces)
    for seed in (1, 2):
        draw = Random(seed).random
        tokens = (b"<title>", b"</title>", b"<tit", b"le>", b"</t", b"itle>")
        for _ in range(24):
            parts = []
            for _ in range(8):
                parts.append(bytes(int(draw() * 256) for _ in range(int(draw() * 16))))
                parts.append(tokens[int(draw() * len(tokens))])
            yield b"".join(parts)


def main():
    reader, other = special(), special()
    assert reader is not other
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, pages = next(iter(jobs.items()))
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
        assert type(pages) is tuple and 4 <= len(pages) <= 64
        assert all(type(p) is bytes and len(p) <= 131072 for p in pages)
        assert 80000 <= sum(map(len, pages)) <= 1600000
        assert all(a[-256:] == b[:256] and a != b for a, b in zip(pages, pages[1:]))
        if previous is not None:
            assert name == previous[0] and pages != previous[1]
        previous = name, pages
        for data in pages:
            splits = list(range(0, len(data), 257)) + [len(data)]
            for m in re.finditer(rb"</?title>", data):
                splits.extend(range(m.start(), m.end() + 1))
            want = verify(data, splits)
            assert want[3][2] >= 0 and want[4][2] >= 0
            result = reader.apply(data)
            exact(result, want)
            saved.append((result, want))
            exact(other.apply(b""), reference(b""))
        print("Seed", seed, len(pages), "pages,", sum(map(len, pages)), "bytes")

    for data in small():
        want = verify(data, range(len(data) + 1))
        exact(reader.apply(data), want)
        exact(other.apply(data), want)
        left = right = scan(b"")
        for i in range(len(data)):
            left = merge(left, scan(data[i:i+1]))
            right = merge(scan(data[-i-1:len(data)-i]), right)
        exact(left, want)
        exact(right, want)

    limit = b"\xff" * 65533 + b"<title>" + b"\x00" * 65524 + b"</title>"
    assert len(limit) == 131072
    exact(reader.apply(limit), verify(limit, (0, 65536, 131071, 131072)))
    for result, want in saved:
        exact(result, want)
    print("Tag offsets, split and merge laws, typed replies and retained answers passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
