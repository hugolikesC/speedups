"""Check allocation boundaries, generator invariants and exact previews."""

from application import fast, finish, label, make, prepare


def check_preview(items):
    expected = tuple(map(finish, map(prepare, items)))
    actual = fast(items)
    assert type(actual) is tuple
    assert all(type(x) is str for x in actual)
    assert actual == expected
    return actual


def check_stages(size, value):
    blocks, extra = divmod(size, 256 * 1024)
    kib = (blocks + bool(extra)) * 256
    assert type(value) is bytes and 1 <= len(value) <= 120
    assert value == str(kib).encode("ascii")

    # The reservation in hundredths of a MiB is always integral.
    hundredths, remainder = divmod(kib * 100, 1024)
    assert remainder == 0
    text = finish(value)
    assert type(text) is str and 1 <= len(text) <= 120
    assert text.isascii() and text.isprintable()
    assert text == "%d.%02d MiB" % divmod(hundredths, 100)


def main():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name

    examples = (
        (0, b"0", "0.00 MiB"),
        (1, b"256", "0.25 MiB"),
        (262_144, b"256", "0.25 MiB"),
        (262_145, b"512", "0.50 MiB"),
        (524_289, b"768", "0.75 MiB"),
        (786_433, b"1024", "1.00 MiB"),
        (1_048_576, b"1024", "1.00 MiB"),
        (1_048_577, b"1280", "1.25 MiB"),
        (1_500_000, b"1536", "1.50 MiB"),
        (10**15, b"976562500096", "953674316.50 MiB"),
    )
    for size, field, text in examples:
        assert prepare(size) == field and finish(field) == text
        check_stages(size, prepare(size))
        assert check_preview((size,)) == (text,)
    values = tuple(size for size, _, _ in examples)
    assert check_preview(values) == tuple(text for _, _, text in examples)
    check_preview(values[::-1] * 7)
    check_preview((1_500_000,) * 8192)
    check_preview(())

    # Cross both sides of block boundaries, including beyond the generator.
    counts = (1, 2, 3, 4, 5, 6, 65_536, 2**31, 10**15 // 262_144)
    edges = tuple(q * 262_144 + d for q in counts for d in (-1, 0, 1))
    for size in edges:
        check_stages(size, prepare(size))
    check_preview(edges + edges[::-1])

    pairs = (
        (0, 0), (1, 1), (7, 3), (32, 1), (129, 17), (257, 256),
        (8192, 1), (8192, 127), (8192, 8191), (8192, 8192),
    )
    for seed in (1, 2):
        reference = tuple(map(prepare, make(seed, 8192, 8192)))
        for n, k in pairs:
            raw = make(seed, n, k)
            assert type(raw) is tuple and len(raw) == len(set(raw)) == n
            assert raw == make(seed, n, k)
            assert all(type(x) is int and 0 <= x <= 10**15 for x in raw)
            fields = tuple(map(prepare, raw))
            assert len(set(fields)) == k
            for i, field in enumerate(fields):
                assert field == reference[i % k]
                check_stages(raw[i], field)
            check_preview(raw)
            check_preview(raw[1::2] + raw[::2])

    a = make(1, 1049, 31)
    b = make(2, 1049, 31)
    assert a != b and prepare(a[0]) != prepare(b[0])
    mixed = tuple(x for pair in zip(a, b[::-1]) for x in pair)
    saved = check_preview(mixed)
    check_preview(mixed[::3] + values + mixed[::-1] + mixed[::3])
    assert saved == check_preview(mixed)
    print("Passed reservation, residue, ordering and type checks.")


if __name__ == "__main__":
    main()
