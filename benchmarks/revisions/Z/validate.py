"""Validate one revision workload and return its direct whole-document replies."""

import random


def _leaves(value, depth=0):
    kind = type(value)
    if value is None or kind is bool:
        return 1
    if kind is int:
        if value.bit_length() > 128:
            raise ValueError("integer magnitude exceeds 128 bits")
        return 1
    if kind is bytes:
        if len(value) > 128:
            raise ValueError("bytes summary exceeds 128 bytes")
        return 1
    if kind is not tuple:
        raise ValueError("unsupported summary type")
    if depth >= 4:
        raise ValueError("more than four tuple layers")
    count = 0
    for item in value:
        count += _leaves(item, depth + 1)
        if count > 64:
            raise ValueError("more than 64 summary leaves")
    return count or 1  # An empty tuple is a terminal node.


def summary_bytes(value):
    """Encode an admitted summary without conflating bool and int, even in tuples."""
    _leaves(value)
    return ascii(value).encode("ascii")


def _unpack(sample):
    if type(sample) is dict:
        if len(sample) != 1:
            raise ValueError("expected exactly one workload")
        name, sample = next(iter(sample.items()))
        words = name.split("-", 3) if type(name) is str else []
        if len(words) not in (2, 3) or not all(
            w.isascii() and w.isalpha() and w.islower() for w in words
        ):
            raise ValueError("expected two or three lowercase ASCII words")
    if type(sample) is not tuple or len(sample) != 3:
        raise ValueError("expected (scan, merge, documents)")
    scan, merge, docs = sample
    if not callable(scan) or not callable(merge):
        raise ValueError("scan and merge must be callable")
    if type(docs) is not list or not 48 <= len(docs) <= 88:
        raise ValueError("expected a list of 48 to 88 snapshots")
    total = 0
    for data in docs:
        if type(data) is not bytes or len(data) > 196608:
            raise ValueError("expected plain bytes of length at most 196608")
        total += len(data)
    if not 1_000_000 <= total <= 8_000_000:
        raise ValueError("total size outside 1000000 to 8000000 bytes")
    if all(len(data) == len(docs[0]) for data in docs):
        raise ValueError("expected a change in snapshot length")
    return scan, merge, docs


def _probes(rng):
    yield b""
    yield b"\xff"
    yield b"\x80\x00a\r\n\xff\x00"
    yield bytes(range(256))
    yield b"\x00" * 257
    yield b"\xff\x00" * 257
    for n in (2, 3, 15, 32, 63, 128, 255, 1025, 4097):
        yield bytes(int(256 * rng.random()) for _ in range(n))


def validate(sample):
    """Check a (scan, merge, documents) tuple or one-entry cases dictionary."""
    scan, merge, docs = _unpack(sample)

    def read(data):
        value = scan(data)
        _leaves(value)
        return value

    def join(a, b, expected, where):
        value = merge(a, b)
        if summary_bytes(value) != summary_bytes(expected):
            raise ValueError(f"merge disagrees with scan at {where}")
        return value

    replies = [read(data) for data in docs]
    empty = read(b"")

    def exercise(data, whole, rng, where):
        if summary_bytes(read(data)) != summary_bytes(whole):
            raise ValueError(f"scan changed on repetition at {where}")
        join(empty, whole, whole, where)
        join(whole, empty, whole, where)

        # Choose one cut in each half, leaving three nonempty pieces if possible.
        n = len(data)
        if n < 3:
            i, j = n // 2, n
        else:
            mid = (n - 1) // 2
            i = 1 + int(mid * rng.random())
            j = mid + 1 + int((n - mid - 1) * rng.random())
        a, b, c = read(data[:i]), read(data[i:j]), read(data[j:])
        ab, bc = read(data[:j]), read(data[i:])
        join(a, bc, whole, where)
        join(ab, c, whole, where)
        left = join(a, b, ab, where)
        right = join(b, c, bc, where)
        join(left, c, whole, where)
        join(a, right, whole, where)

    rng = random.Random(1)
    for index, data in enumerate(docs):
        exercise(data, replies[index], rng, f"snapshot {index}")

    rng = random.Random(2)
    for index, data in enumerate(_probes(rng)):
        where = f"probe {index}"
        whole = read(data)
        exercise(data, whole, rng, where)
        if len(data) <= 256:
            for cut in range(len(data) + 1):
                join(read(data[:cut]), read(data[cut:]), whole, f"{where} cut {cut}")
    return replies
