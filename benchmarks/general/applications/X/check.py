"""Check marker semantics and the ordered merge law without a library engine."""

from random import Random
import re

from workload import cases, merge, scan, special


def oracle(data):
    tags = re.findall(rb"\[(NEW|ACT|HLD|ESC)\]", data)
    return (tags.count(b"NEW"), tags.count(b"ACT"), tags.count(b"HLD"),
            tags.count(b"ESC"), data[:4], data[-4:])


def exact(result, expected):
    assert type(result) is tuple and len(result) == 6
    assert all(type(x) is int for x in result[:4])
    assert all(type(x) is bytes for x in result[4:])
    assert result == expected
    assert len(repr(result)) <= 8192


def splits(data, positions):
    expected = oracle(data)
    exact(scan(data), expected)
    for p in positions:
        exact(merge(scan(data[:p]), scan(data[p:])), expected)


def edges():
    for data in (b"", b"x", b"[NEW", b"[ESC]", b"[HLD][HLD][END]",
                 b"[[NEW][ACT]xx\xff[ESC][HLD][NEW]\x00[ACT"):
        splits(data, range(len(data) + 1))
        for p in range(len(data) + 1):
            for q in range(p, len(data) + 1):
                a, b, c = scan(data[:p]), scan(data[p:q]), scan(data[q:])
                exact(merge(a, merge(b, c)), oracle(data))
                exact(merge(merge(a, b), c), oracle(data))

    engine = special()
    other = special()
    saved = []
    for boundary in (2048, 4096, 6144):
        for shift in range(-5, 6):
            head = b"z" * (boundary + shift)
            for last in (b"[NEW]", b"[ESC]", b"[NEW", b"[NEW][ACT]"):
                data = head + last + b"\x00" * 17
                answer = engine.apply(data)
                saved.append((answer, oracle(data)))
                exact(other.apply(data[::-1]), oracle(data[::-1]))
                exact(engine.apply(data), oracle(data))
            exact(engine.apply(head), oracle(head))
    exact(engine.apply(b""), oracle(b""))
    del engine, other
    for answer, wanted in saved:
        exact(answer, wanted)


def main():
    edges()
    previous = None
    saved = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and len(batch) == 1
        assert batch == cases(seed)
        name, exports = next(iter(batch.items()))
        assert type(name) is str and 1 <= len(name) <= 60
        assert re.fullmatch(r"[a-zA-Z0-9 -]+", name)
        assert type(exports) is tuple and 4 <= len(exports) <= 64
        assert all(type(d) is bytes and len(d) <= 131072 for d in exports)
        total = sum(map(len, exports))
        assert 80000 <= total <= 1600000
        if previous is not None:
            assert name == previous[0] and exports != previous[1]
        previous = name, exports
        engine = special()
        random = Random(seed).random
        for data in exports:
            wanted = oracle(data)
            answer = engine.apply(data)
            exact(answer, wanted)
            saved.append((answer, wanted))
            start = data.index(b"[")
            cuts = [0, len(data), 2047, 2048, 2049]
            cuts.extend(range(start, start + 6))
            cuts.extend(int(random() * len(data)) for _ in range(4))
            splits(data, cuts)
        # Mixed raw bytes, NULs, partial tags, insertions and shifts.
        for size in (0, 3, 255, 2047, 2049, 4121, 8107):
            raw = bytes(int(random() * 256) for _ in range(size))
            for p in (0, size // 2, size):
                data = raw[:p] + b"[ACT][ESC][NEW" + raw[p:]
                splits(data, range(p, p + 15))
                exact(engine.apply(data), oracle(data))
        del engine
        print("seed", seed, "snapshots", len(exports), "bytes", total)
    for answer, expected in reversed(saved):
        exact(answer, expected)
    print("ok")


if __name__ == "__main__":
    main()
