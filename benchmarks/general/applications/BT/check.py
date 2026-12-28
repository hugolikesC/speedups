"""Check pagination byte by byte and across arbitrary fragment boundaries."""

from itertools import product
from random import Random

from workload import cases, merge, scan, special


def reference(data):
    first = None
    feeds = sheets = overflow = peak = rows = breaks = 0
    pending = False
    for byte in data:
        if byte == 12:
            if not rows:
                sheets += 1
            if first is None:
                first = breaks, pending
            feeds += 1
            rows = breaks = 0
            pending = False
            continue
        if not pending:
            if rows % 60 == 0:
                sheets += 1
            rows += 1
            if rows == 61:
                overflow += 1
            if rows > peak:
                peak = rows
        pending = byte != 10
        if not pending:
            breaks += 1
    tail = breaks, pending
    return feeds, sheets, overflow, peak, first if first is not None else tail, tail


def exact(result, want):
    assert type(result) is tuple and result == want, (result, want)
    assert all(type(n) is int and n.bit_length() <= 256 for n in result[:4])
    for edge in result[4:]:
        assert type(edge) is tuple and type(edge[0]) is int and type(edge[1]) is bool
        assert edge[0].bit_length() <= 256
    assert len(repr(result)) <= 8192


def cuts(data, points, expected):
    previous = scan(b"")
    fragments = []
    start = 0
    for p in sorted(set(points) | {0, len(data)}):
        exact(merge(scan(data[:p]), scan(data[p:])), expected)
        fragment = scan(data[start:p])
        previous = merge(previous, fragment)
        fragments.append(fragment)
        start = p
    exact(previous, expected)
    suffix = scan(b"")
    for fragment in reversed(fragments):
        suffix = merge(fragment, suffix)
    exact(suffix, expected)


def small():
    press = special()
    for length in range(5):
        for word in product((0, 10, 12, 255), repeat=length):
            data = bytes(word)
            want = reference(data)
            exact(scan(data), want)
            exact(press.apply(data), want)
            for i in range(length + 1):
                for j in range(i, length + 1):
                    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
                    exact(merge(merge(a, b), c), want)
                    exact(merge(a, merge(b, c)), want)
    for lines in (0, 1, 59, 60, 61, 119, 120, 121):
        data = b"\f" + b"X\r\n" * lines + b"\x00\xff\f\fZ\n"
        want = reference(data)
        exact(press.apply(data), want)
        exact(scan(data), want)
        cuts(data, range(len(data) + 1), want)
    exact(scan(b"A\n\f\fB"), (2, 3, 0, 1, (1, False), (0, True)))


def generated(seed):
    samples = cases(seed)
    assert type(samples) is dict and len(samples) == 1
    name, = samples
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    series = samples[name]
    assert type(series) is tuple and 4 <= len(series) <= 64
    assert all(type(d) is bytes and len(d) <= 131072 for d in series)
    assert 80000 <= sum(map(len, series)) <= 1600000 and b"" in series
    assert samples == cases(seed)
    draw = Random(seed).random
    press, other = special(), special()
    saved = []
    turnover = 0
    prior = set()
    for data in series:
        sections = {s for s in data.split(b"\f") if s}
        if prior and sections and prior.isdisjoint(sections):
            turnover += 1
        prior = sections
        want = reference(data)
        exact(scan(data), want)
        answer = press.apply(data)
        exact(answer, want)
        saved.append((answer, want))
        points = [int(draw() * (len(data) + 1)) for _ in range(8)]
        for delimiter in (b"\n", b"\r", b"\f"):
            at = data.find(delimiter)
            if at >= 0:
                points.extend((at, at + 1))
        cuts(data, points, want)
        exact(other.apply(b"\f\x80"), reference(b"\f\x80"))
    assert turnover >= 4
    for data in (b"", bytes(int(draw() * 256) for _ in range(4097)),
                 bytes(range(256)) * 512, b"x" * 131072):
        want = reference(data)
        exact(scan(data), want)
        exact(press.apply(data), want)
        exact(press.apply(data), want)
        cuts(data, range(0, len(data), 8191), want)
    del press, other
    for answer, want in saved:
        exact(answer, want)
    print(seed, len(series), sum(map(len, series)), max(map(len, series)), turnover)
    return name, series


def main():
    small()
    print("seed snapshots bytes largest full-replacements")
    a, first = generated(1)
    b, second = generated(2)
    assert a == b and first != second
    print("Pagination checks passed")


if __name__ == "__main__":
    main()
