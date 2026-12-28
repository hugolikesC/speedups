"""Small adversarial and differential checks for the packed selector."""

from collections import Counter
from random import Random

from experiment import boxed, direct, scalar, screened, select


def check(data, stride, keys):
    before = bytes(data)
    w = len(keys[0]) if keys else 0
    rows = (before[i:i + stride] for i in range(0, len(before), stride))
    expected = tuple(row for row in rows if row[:w] in keys)
    saved = []
    for method in (boxed, direct, scalar, screened):
        work = Counter()
        reply = select(data, stride, keys, method, work)
        assert reply == expected and data == before
        assert type(reply) is tuple and all(type(row) is bytes for row in reply)
        assert work["out_bytes"] == len(expected) * stride
        saved.append(reply)
    data.clear()
    assert all(reply == expected for reply in saved)
    return work


def boundaries():
    for n in (16, 17):
        frame = bytearray(b"a" * n + b"z" * (256 - n))
        work = check(frame, 1, (b"a",))
        assert work["visits"] == (16 if n == 16 else 256)

    # Unaligned and cross-record matches, plus two misleading last bytes.
    data = bytearray((b"QZAZA" + b"ZBAZA" * 255) * 2)
    work = check(data, 5, (b"AZ", b"AZ"))
    assert work["exact"] == 2 and work["out"] == 0

    # Last pilot row, first row of a rejected tile and final row all match.
    data = bytearray(b"xx00" * 255 + b"AZ01AZ02" + b"QZ00" * 2047 + b"AZ03")
    work = check(data, 4, (b"AZ",))
    assert (work["out"], work["visits"], work["find_span"]) == (3, 2050, 256)

    # One-row tail after an accepted full tile.
    data = bytearray(b"xx" * 2304 + b"AZ")
    work = check(data, 2, (b"AZ",))
    assert work["out"] == work["visits"] == 1

    for k in (0, 8, 9):
        keys = tuple(bytes([i]) for i in range(k))
        work = check(bytearray(range(256)), 1, keys)
        assert work["boxes"] == (256 if k == 9 else 0)

    # Reuse the raw ID and change membership with the next call.
    frame = bytearray(b"AXBY" * 128)
    saved = select(frame, 2, (b"A",))
    frame[:] = b"BZAW" * 128
    assert select(frame, 2, (b"B",)) == (b"BZ",) * 128
    assert saved == (b"AX",) * 128


def mixed():
    for seed in (1, 2):
        rng = Random(seed)
        for n in (0, 1, 255, 256, 257, 2303, 2304, 2305, 4353):
            for stride, width in ((1, 1), (7, 3), (32, 16), (19, 19)):
                data = bytearray(rng.randbytes(n * stride))
                keys = [rng.randbytes(width)]
                if n:
                    for j in (0, n // 2, n - 1):
                        i = j * stride
                        keys.append(bytes(data[i:i + width]))
                check(data, stride, tuple(keys))


if __name__ == "__main__":
    boundaries()
    mixed()
    print("Packed selection checks passed")
