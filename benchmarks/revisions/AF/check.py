"""Standalone differential checks for workload.py."""

from random import Random

from workload import cases, merge, scan, special


def reference(data):
    first = None
    longest = start = 0
    while True:
        end = data.find(b"\n", start)
        if end < 0:
            break
        if first is None:
            first = end
        longest = max(longest, end - start)
        start = end + 1
    tail = len(data) - start
    if first is None:
        return tail, tail, tail, False
    return first, tail, max(longest, tail), True


def short_inputs():
    engine = special(scan, merge)
    words = [b""]
    for _ in range(6):
        for word in words:
            expected = reference(word)
            assert scan(word) == expected == engine.apply(word)
            for cut in range(len(word) + 1):
                assert merge(scan(word[:cut]), scan(word[cut:])) == expected
        words = [w + c for w in words for c in (b"\n", b"\r", b"\0", b"\xff")]


def history(docs, rng):
    a = special(scan, merge)
    b = special(scan, merge)
    saved = []
    for forward, backward in zip(docs, reversed(docs)):
        for engine, data in ((a, forward), (b, backward)):
            expected = reference(data)
            assert scan(data) == expected
            result = engine.apply(data)
            assert result == expected
            saved.append((result, expected))

            i, j = sorted(int(rng.random() * (len(data) + 1)) for _ in range(2))
            x, y, z = scan(data[:i]), scan(data[i:j]), scan(data[j:])
            assert merge(merge(x, y), z) == merge(x, merge(y, z)) == expected
    del a, b, engine
    assert all(result == expected for result, expected in saved)


def adversarial(rng):
    a = b"a" * 4095 + b"\n"
    b = b"b" * 4095 + b"\n"
    c = b"c" * 4096
    peak = b"!" * 20000
    history([
        b"", b"\n", b"\r\n", bytes(range(256)), b"\n" * 8192,
        a + b + c, a[:-1] + b + c, a + b + c, a + b"\n" + b + c,
        a + peak + b"\n" + b + c, a + b"x\n" + b + c, b + c,
        a * 6, a * 3, a * 3, a * 8, a * 2 + b, a * 2 + b + peak,
        peak, b"", peak + b"\n", b"\n" + peak, peak + b"\n" + peak,
    ], rng)

    def binary(n):
        return bytes(int(rng.random() * 256) for _ in range(n))

    docs = [binary(32768)]
    for _ in range(48):
        old = docs[-1]
        at = int(rng.random() * (len(old) + 1))
        skip = int(rng.random() * 1600)
        docs.append(old[:at] + binary(int(rng.random() * 1600)) + old[at + skip:])
    history(docs, rng)


def generated(seed, rng):
    case = cases(seed)
    assert list(case) == ["harbor-prose"]
    read, combine, docs = case["harbor-prose"]
    assert read is scan and combine is merge
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert cases(seed)["harbor-prose"][2] == docs
    assert all(x != y for x, y in zip(docs, docs[1:]))
    assert len(set(map(len, docs))) > 1
    assert len({scan(d)[2] for d in docs}) > 1
    history(docs, rng)
    return docs[0]


def main():
    short_inputs()
    starts = []
    for seed in (1, 2):
        rng = Random(seed)
        adversarial(rng)
        starts.append(generated(seed, rng))
    assert starts[0] != starts[1]
    print("Checks passed.")


if __name__ == "__main__":
    main()
