"""Independent channel arithmetic and checks of the two-stage batch contract."""

from decimal import Decimal, localcontext

import application


def printable(data):
    return type(data) is bytes and 1 <= len(data) <= 120 and all(32 <= c <= 126 for c in data)


def reference_channels():
    # Check rounding independently of binary floating point at all 256 inputs.
    with localcontext() as ctx:
        ctx.prec = 40
        parts = []
        for c in range(256):
            u = Decimal(c) / 255
            if c <= 10:
                v = u / Decimal("12.92")
            else:
                v = ((u + Decimal("0.055")) / Decimal("1.055")) ** Decimal("2.4")
            parts.append(f"{c} -> {v:.5f}".encode("ascii"))
    return parts


def verify(items, parts):
    results = application.fast(items)
    assert type(results) is tuple and len(results) == len(items)
    assert all(printable(row) for row in results)
    direct = tuple(map(application.finish, map(application.prepare, items)))
    assert all(type(row) is bytes for row in direct)
    assert results == direct
    for item, row in zip(items, results):
        digits = item[-6:].decode("ascii")
        rgb = bytes.fromhex(digits)
        assert application.prepare(item) == int.from_bytes(rgb, "big")
        r, g, b = rgb
        expected = b"#%06X  R %b  G %b  B %b" % (
            int.from_bytes(rgb, "big"), parts[r], parts[g], parts[b]
        )
        assert row == expected


def hand_examples(parts):
    known = (
        (b"Panel fill #000000", 0,
         b"#000000  R 0 -> 0.00000  G 0 -> 0.00000  B 0 -> 0.00000"),
        (b"Rim stroke #FFFFFF", 16777215,
         b"#FFFFFF  R 255 -> 1.00000  G 255 -> 1.00000  B 255 -> 1.00000"),
        (b"Frame fill #ff8000", 0xFF8000,
         b"#FF8000  R 255 -> 1.00000  G 128 -> 0.21586  B 0 -> 0.00000"),
        (b"Edge stroke #0A0b01", 0x0A0B01,
         b"#0A0B01  R 10 -> 0.00304  G 11 -> 0.00335  B 1 -> 0.00030"),
    )
    for item, value, row in known:
        assert application.prepare(item) == value
        assert application.finish(value) == row
        assert application.fast((item,)) == (row,)
    verify(tuple(item for item, _, _ in known) * 3 + (b"Second fill #FF8000",), parts)
    # Every channel position traverses the complete byte domain.
    ramp = tuple(b"Channel test #%02X%02X%02X" % (i, 255 - i, (i + 13) % 256)
                 for i in range(256))
    verify(ramp, parts)


def project(seed, parts):
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    for n, k in ((0, 0), (1, 1), (2, 2), (32, 1), (129, 17), (257, 256),
                 (1025, 3), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n and all(printable(x) for x in items)
        values = tuple(map(application.prepare, items))
        assert all(type(v) is int and 0 <= v < 2**24 for v in values)
        assert len(set(values)) == k
        assert values == tuple(pool[i % k] for i in range(n))
        verify(items, parts)
        permuted = items[1::2][::-1] + items[::2]
        expected = tuple(map(application.finish, map(application.prepare, permuted)))
        assert application.fast(permuted) == expected
    return full


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert all(32 <= ord(c) <= 126 for c in name)
    parts = reference_channels()
    hand_examples(parts)
    first, second = project(1, parts), project(2, parts)
    assert first != second
    mixed = first[::47] + second[::-37]
    verify(mixed[::-1] + mixed + (first[0],) * 7, parts)
    verify((second[-1],) * 23, parts)
    verify((), parts)
    print("Passed hand examples, full channel check, distinct and recurring palettes, permutations and mixed boards.")


if __name__ == "__main__":
    main()
