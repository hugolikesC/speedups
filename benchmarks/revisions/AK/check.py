"""Standalone correctness checks for the source tag workload."""

from random import Random

from workload import cases, merge, scan, special


TAG = b"TODO:"


def naive(data):
    # Test every possible initial T, including ones inside near misses.
    hits = 0
    i = data.find(b"T")
    while i != -1:
        if data[i:i + 5] == TAG:
            hits += 1
        i = data.find(b"T", i + 1)
    return hits, data[:4], data[-4:]


def check_split(data, i, j, expected):
    a, b, c = scan(data[:i]), scan(data[i:j]), scan(data[j:])
    assert merge(merge(a, b), c) == merge(a, merge(b, c)) == expected


def check_stream(docs):
    expected = [naive(d) for d in docs]
    assert [scan(d) for d in docs] == expected
    forward, backward = special(scan, merge), special(scan, merge)
    saved = []
    for i, data in enumerate(docs):
        result = forward.apply(data)
        assert result == expected[i]
        assert backward.apply(docs[-1 - i]) == expected[-1 - i]
        saved.append(result)
    del forward, backward
    assert saved == expected


def check_edges():
    tiny = [b"", b"T", b"TODO", TAG, TAG * 3, b"TOTODO:TODO",
            b"todo:TODO?TODO::", b"\xffTODO:\x00TODO:", b""]
    for i in range(6):
        tiny.extend([TAG[:i] + b"\x00" + TAG[i:], TAG, TAG[:i] + TAG[i + 1:]])
    for data in tiny:
        expected = naive(data)
        for i in range(len(data) + 1):
            for j in range(i, len(data) + 1):
                check_split(data, i, j, expected)
    binary = bytes(range(256)) + TAG + bytes(reversed(range(256)))
    expected = naive(binary)
    for i in range(len(binary) + 1):
        check_split(binary, i, i, expected)
    check_stream(tiny + [binary, binary, b""])

    # Align both ends of a 1024-byte edit with every cut through the tag.
    fill = b"TODO:xyz" * 1024
    docs = []
    for i in range(6):
        left = (fill + TAG[:i])[-8192:]
        right = (TAG[i:] + fill)[:8192]
        middle = TAG[i:] + b"." * 1019 + TAG[:i]
        for a, b in ((left, right), (left, b""), (b"", right)):
            docs.extend([a + b"." * 1024 + b, a + middle + b,
                         a + b, a + b"\xff" + b, a + b])
    check_stream(docs + [fill * 4, fill, b"?", b""])


def check_seed(seed):
    rng = Random(seed)
    random_bytes = bytes(int(rng.random() * 256) for _ in range(24000))
    edits = [random_bytes]
    for _ in range(64):
        data = edits[-1]
        pos = int(rng.random() * (len(data) + 1))
        width = int(rng.random() * 257)
        edits.append(data[:pos] + TAG + data[pos + width:])
    check_stream(edits)

    workload = cases(seed)
    assert list(workload) == ["todo-edits"]
    scan_fn, merge_fn, docs = workload["todo-edits"]
    assert scan_fn is scan and merge_fn is merge
    assert type(docs) is list and 48 <= len(docs) <= 88
    assert all(type(d) is bytes and len(d) <= 196608 for d in docs)
    assert 1_000_000 <= sum(map(len, docs)) <= 8_000_000
    assert docs == cases(seed)["todo-edits"][2]
    check_stream(docs)
    for data in docs + edits:
        expected = naive(data)
        cut = int(rng.random() * (len(data) + 1))
        end = cut + int(rng.random() * (len(data) - cut + 1))
        check_split(data, cut, end, expected)
        pos = data.find(TAG)
        if pos >= 0:
            for k in range(1, 5):
                check_split(data, pos + k, pos + k, expected)


if __name__ == "__main__":
    check_edges()
    check_seed(1)
    check_seed(2)
    print("OK")
