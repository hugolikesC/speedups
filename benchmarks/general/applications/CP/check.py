"""Differential and split checks using a Unicode decoding oracle."""

from random import Random

from workload import cases, merge, scan, special


POINTS = (0xA0, 0xAD, 0x202F, 0x200B, 0x2060, 0xFFFD)


def reference(data):
    # Keep malformed bytes as surrogates so they cannot introduce U+FFFD.
    text = data.decode("utf-8", errors="surrogateescape")
    counts = tuple(text.count(chr(cp)) for cp in POINTS)
    return len(data), counts, data[:2], data[-2:]


def exact(result, expected):
    assert type(result) is tuple and result == expected
    n, counts, head, tail = result
    assert type(n) is int and type(counts) is tuple
    assert all(type(c) is int for c in counts)
    assert type(head) is type(tail) is bytes and len(repr(result)) <= 8192


def split_checks(data, cuts):
    want = reference(data)
    exact(scan(data), want)
    for i in cuts:
        exact(merge(scan(data[:i]), scan(data[i:])), want)


def session(data):
    left, right = special(), special()
    saved = []
    for a, b in zip(data, reversed(data)):
        for proof, snapshot in ((left, a), (right, b)):
            expected = reference(snapshot)
            result = proof.apply(snapshot)
            exact(result, expected)
            saved.append((result, expected))
    del proof, left, right
    for result, expected in saved:
        exact(result, expected)


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and cases(seed) == jobs
    name, = jobs
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    data = jobs[name]
    assert type(data) is tuple and 4 <= len(data) <= 64
    assert all(type(s) is bytes and len(s) <= 131072 for s in data)
    total = sum(map(len, data))
    assert 80000 <= total <= 1600000
    for s in data:
        n = len(s)
        split_checks(s, (0, n // 2, max(0, n - 1), n))
    session(data)
    print("Seed", seed, "snapshots", len(data), "total bytes", total)
    return name, data


def boundaries():
    words = tuple(chr(cp).encode("utf-8") for cp in POINTS)
    sample = b"\x80" + b"".join(words) + b"\xe2\x80"
    want = reference(sample)
    for i in range(len(sample) + 1):
        for j in range(i, len(sample) + 1):
            a, b, c = scan(sample[:i]), scan(sample[i:j]), scan(sample[j:])
            exact(merge(merge(a, b), c), want)
            exact(merge(a, merge(b, c)), want)

    for s in (b"", b"\x00", b"\xff\xfe", bytes(range(256)), sample * 3):
        split_checks(s, range(len(s) + 1))

    for seed in (1, 2):
        draw = Random(seed).random
        data = bytearray(int(draw() * 256) for _ in range(377))
        for word in words:
            at = int(draw() * (len(data) - len(word)))
            data[at:at + len(word)] = word
        split_checks(bytes(data), range(len(data) + 1))

    # Insert, remove and split a mark at either edge of a matched block.
    edits = [b"", b"\xff" * 1023, sample * 70]
    for word in words:
        for cut in range(1, len(word)):
            a = b"p" * (1536 - cut) + word[:cut]
            b = word[cut:] + b"q" * (2048 - len(word) + cut)
            edits.extend((a + b, a + b"\x00" + b, a + b, a + b, a + b[1:]))
    edits.extend((b"", sample, bytes(range(256)) * 512, b"", b"\xef\xbf\xbd"))
    session(edits)


def main():
    name1, data1 = generated(1)
    name2, data2 = generated(2)
    assert name1 == name2 and data1 != data2
    boundaries()
    print("Merge, binary data, boundary edits and saved reports passed.")


if __name__ == "__main__":
    main()
