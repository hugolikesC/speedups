"""Verify the online replies and concatenation law against a bytewise reader."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    trades = (b"PT", b"FL", b"BL", b"CB")
    hits = [None] * len(trades)
    for i in range(len(data) - 11):
        if data[i] != 30 or data[i + 1:i + 3] != b"O|" or data[i + 5] != 124:
            continue
        trade = data[i + 3:i + 5]
        if trade in trades:
            k = trades.index(trade)
            if hits[k] is None:
                hits[k] = (i, data[i + 6:i + 12])
    return len(data), data[:11], data[-11:], tuple(hits)


def exact(got, want):
    assert type(got) is type(want)
    if type(want) is tuple:
        assert len(got) == len(want)
        for x, y in zip(got, want):
            exact(x, y)
    else:
        assert got == want


def verify(engine, data):
    want = reference(data)
    reply = engine.apply(data)
    exact(reply, want)
    exact(scan(data), want)
    assert len(repr(reply)) <= 8192
    n = len(data)
    if n <= 256:
        cuts = range(n + 1)
    else:
        cuts = [0, n] + list(range(0, n, max(1, n // 37)))
        for hit in want[-1]:
            if hit is not None:
                cuts.extend(range(hit[0], hit[0] + 13))
    for i in cuts:
        exact(merge(scan(data[:i]), scan(data[i:])), want)
        j = min(n, i + i % 13)
        a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
        exact(merge(merge(a, b), c), want)
        exact(merge(a, merge(b, c)), want)
    if n <= 256:
        result = scan(b"")
        for x in data:
            result = merge(result, scan(bytes([x])))
        exact(result, want)
    return reply, want


def edge_cases():
    paint = b"\x1eO|PT|"
    blind = b"\x1eO|BL|"
    yield b""
    yield b"\xff"
    yield bytes(range(256))
    yield paint + b"01234"
    yield paint + b"012345"
    yield b"\x1eA|PT|012345" + paint + b"\xff\0\t\n!?"
    yield paint + blind + paint + b"111111" + paint + b"222222"
    yield b"\x1eO|XX|999999\x1eH|FL|555555" + blind
    yield b"." * 131060 + b"\x1eO|CB|123456"
    for seed in (1, 2):
        draw = Random(seed).random
        for _ in range(32):
            raw = bytes(int(draw() * 256) for _ in range(int(draw() * 160)))
            pos = int(draw() * (len(raw) + 1))
            yield raw[:pos] + b"\x1eO|FL|" + raw[pos:] + paint + raw[:4]


def main():
    one, two = special(), special()
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        name, frames = next(iter(jobs.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(frames) is tuple and 4 <= len(frames) <= 64
        assert all(type(f) is bytes and len(f) <= 131072 for f in frames)
        total = sum(map(len, frames))
        assert 80000 <= total <= 1600000
        if previous is not None:
            assert previous[0] == name and previous[1] != frames
        previous = name, frames
        for frame in frames:
            saved.append(verify(one, frame))
        assert cases(seed) == jobs
        print(seed, len(frames), total)
    for data in edge_cases():
        saved.append(verify(two, data))
        exact(one.apply(data), saved[-1][1])
    del one, two
    for answer, want in saved:
        exact(answer, want)
    print("ok")


if __name__ == "__main__":
    main()
