"""Deterministic byte-delta tests. Run directly or call run()."""

from hashlib import sha256
from random import Random
from struct import pack
from zlib import crc32

if __package__:
    from . import byte_delta as codec
else:
    import byte_delta as codec


def _frame(base, target, body, mode=1, size=None):
    # Independent wire writer for malformed records with a valid frame CRC.
    head = pack(">4sBII16s16s", b"BDL1", mode, len(base),
                len(target) if size is None else size,
                sha256(base).digest()[:16], sha256(target).digest()[:16])
    return head + pack(">I", crc32(head + body)) + body


def _copy(n, offset=0):
    return pack(">II", 0x80000000 | n, offset)


def _lit(data):
    return pack(">I", len(data)) + data


def _reject(base, patch, *, limit=1 << 20, error=codec.DeltaError):
    try:
        codec.decode(base, patch, max_output_size=limit)
    except error:
        return
    raise AssertionError("invalid input accepted")


def _roundtrip(old, new):
    patch = codec.encode(old, new)
    assert isinstance(patch, bytes)
    assert len(patch) <= len(new) + 49
    restored = codec.decode(old, patch, max_output_size=len(new))
    assert type(restored) is bytes and restored == new
    return patch


def test_wire():
    b = bytes(range(64))
    assert _roundtrip(b"", b"") == _frame(b"", b"", b"", 0)
    assert _roundtrip(b, b"xyz") == _frame(b, b"xyz", b"xyz", 0)
    assert _roundtrip(b, b) == _frame(b, b, _copy(len(b)))
    target = b[:32] + b"\0\xff" + b[32:]
    assert _roundtrip(b, target) == _frame(b, target, _copy(32) + _lit(b"\0\xff") + _copy(32, 32))
    # Decoder compatibility does not depend on an encoder's anchor policy.
    expected = b[32:] + b[:32] + b[:32]
    assert codec.decode(b, _frame(b, expected, _copy(32, 32) + _copy(32)*2)) == expected


def test_edges():
    rng = Random(18273)
    for k in (0, 1, 7, 15, 16, 17, 23, 24, 25, 31, 32, 127, 128, 129,
              511, 512, 513, 1023, 1024, 8191, 8192, 8193):
        b = rng.randbytes(k)
        for t in (b"", b, b[::-1], b[:k//2], b + b, b"\0" + b + b"\xff",
                  b[10:] + b[:10], rng.randbytes(k)):
            _roundtrip(b, t)
    for seed in (b"\0", b"a", b"\n", b"abc\n", bytes(range(256))):
        b = (seed * (16384//len(seed)+1))[:16384]
        patch = _roundtrip(b, b[:200] + b"new" + b[200:7000] + b[7300:])
        assert len(patch) < 1024


def test_reuse():
    rng = Random(192331)
    blocks = [rng.randbytes(16384) for _ in range(8)]
    base = b"".join(blocks)
    index = codec.DeltaIndex(base)
    moved = [5, 3, 4, 0, 1, 2, 6, 7]
    for target in (b"".join(blocks[i] for i in moved),
                   b"shifted" + b"".join(reversed(blocks)) + b"x",
                   b"".join(blocks[i] * 2 for i in moved)):
        p = index.encode(target)
        assert p == _roundtrip(base, target)
        assert index.decode(p) == target
        assert len(p) < 4096
    unrelated = rng.randbytes(len(base))
    raw = index.encode(unrelated)
    assert raw[4] == 0 and raw[49:] == unrelated
    assert index.decode(raw) == unrelated
    _reject(bytes(len(base)), raw)


def test_corruption():
    base = bytes(range(256))
    target = base[:100] + b"edited" + base[105:]
    patch = _roundtrip(base, target)
    _reject(base[::-1], patch)
    _reject(base[:-1], patch)
    _reject(base, patch, limit=len(target)-1)
    _reject(base, patch, limit=-1, error=ValueError)
    _reject(base, patch, limit=True, error=TypeError)
    _reject(base, patch + b"!")

    for i in range(len(patch)):
        _reject(base, patch[:i])
        corrupt = bytearray(patch)
        corrupt[i] ^= 1 << (i % 8)
        _reject(base, bytes(corrupt))

    corrupt_bodies = [
        b"", b"\0", _copy(0), _copy(15), _copy(128, 129), _copy(257),
        _copy(256)[:-1], _copy(255), _copy(256) + b"\0", _copy(256) + _copy(16),
        _copy(256) + _lit(b"x"), _lit(b"ab") + _lit(b"cd") + _copy(252, 4),
        pack(">I", 0), pack(">I", 200) + base[:2], _copy(128) * 2,
        _copy(16, 0xffffffff), b"x"*len(base),
    ]
    for body in corrupt_bodies:
        _reject(base, _frame(base, base, body))
    _reject(base, _frame(base, base, _copy(256), mode=5))
    _reject(base, _frame(base, base, base[:-1], mode=0))
    _reject(base, _frame(base, base, b"y"*256, mode=0))
    _reject(base, _frame(base, base, _copy(256), size=0xffffffff), limit=2**40)
    _reject(base, _frame(base, base, _copy(256), size=200_000_000), limit=1024)
    _reject(base, bytearray(patch), error=TypeError)
    _reject(bytearray(base), patch, error=TypeError)
    try:
        codec.encode(base, "text")
    except TypeError:
        pass
    else:
        raise AssertionError("non-byte target accepted")


def test_changes():
    rng = Random(716423)
    previous = b""
    for i in range(400):
        if i % 7 == 0:
            previous = rng.randbytes(rng.randrange(100, 8193))
        s = bytearray(previous)
        for _ in range(rng.randrange(1, 15)):
            p = rng.randrange(len(s)+1)
            k = rng.randrange(1, 257)
            change = rng.choice([b"", rng.randbytes(k), b"\n"*k, bytes(s[:k])])
            s[p:p+rng.randrange(257)] = change
        target = bytes(s)
        patch = _roundtrip(previous, target)
        previous = codec.decode(previous, patch)


def test_dense_and_shifted():
    rng = Random(418)
    size = 1 << 16
    b = rng.randbytes(size)
    for step in (16, 31, 32, 64, 128, 255, 1024, 8192):
        v = bytearray(b)
        for j in range(step//2, size, step):
            v[j] ^= 1
        p = _roundtrip(b, bytes(v))
        if step >= 32:
            assert len(p) < size//2
        _roundtrip(b, b"shift" + bytes(v))
    p = _roundtrip(b"A"*size, (b"A"*63 + b"B") * (size//64))
    assert len(p) < size//3
    _roundtrip((b"A"*31+b"X")*1024, (b"A"*31+b"Y")*1024)
    _roundtrip((b"1234"*16+b"6789"*16)*512, (b"1234"*16+b"6789"*8)*682)
    for shift in (1, 7, 257, 8193, 31001):
        p = _roundtrip(b, b[shift:] + b[:shift])
        assert len(p) < 1024
    huge = b"\0"*(2**20)
    for target in (huge+b"\1", huge[:-1]+b"\1", b"\1"+huge):
        assert len(_roundtrip(huge, target)) < 128


def test_colliding_anchors():
    # Force every sparse dictionary key into the same hash bucket. The
    # original bytes must still be compared for equality on every match.
    class Colliding(bytes):
        def __hash__(self):
            return 0

        def __getitem__(self, key):
            value = super().__getitem__(key)
            return Colliding(value) if isinstance(key, slice) else value

    rng = Random(136)
    data = rng.randbytes(32768)
    base = Colliding(data)
    rotated = Colliding(data[16384:] + data[:16384])
    assert hash(base[:24]) == hash(base[16384:16408]) and base[:24] != base[16384:16408]
    index = codec.DeltaIndex(base)
    # Public methods normalize bytes subclasses. Inject collision keys
    # immediately before the internal matcher to exercise its dictionary.
    index._base = base
    mode, body = index._body(rotated)
    assert index._anchors and len(index._anchors) > 2
    patch = _frame(data, bytes(rotated), body, mode)
    assert len(patch) < 256
    assert index.decode(patch) == rotated
    assert codec.decode(data, patch) == rotated
    _roundtrip(base, Colliding(rng.randbytes(len(data))))


def test_overridden_equality():
    class Caseless(bytes):
        def __eq__(self, other):
            return self.lower() == other.lower()

    old = b"abcdefghijklmnop"
    target = Caseless(old.upper())
    assert old == target
    patch = codec.encode(old, target)
    assert codec.decode(old, patch) == old.upper()
    assert codec.decode(Caseless(old), Caseless(patch)) == old.upper()


def run():
    if not __debug__:
        raise RuntimeError("Run these tests with assertions enabled")
    tests = (test_wire, test_edges, test_reuse, test_corruption, test_changes,
             test_dense_and_shifted, test_colliding_anchors, test_overridden_equality)
    for test in tests:
        test()
    return len(tests)


if __name__ == "__main__":
    print(f"Passed {run()} byte-delta test groups.")
