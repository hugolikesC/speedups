"""Check complete batches against scalar results and a character table."""

import application


def check_batch(items, table):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and len(result) == len(items)
    assert result == expected
    for item, name, value in zip(items, result, expected):
        assert type(name) is str and type(value) is str
        assert name == item.translate(table) and len(name) <= 128


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    examples = (
        ("Front Spot 00000001", "FRONT_SPOT_00000001"),
        ("Rear PAR 00000128", "REAR_PAR_00000128"),
        ("Left Strobe 00124370", "LEFT_STROBE_00124370"),
        ("Right Wash 02100004", "RIGHT_WASH_02100004"),
    )
    for raw, expected in examples:
        assert application.convert(raw) == expected
    assert application.fast(tuple(x for x, _ in examples)) == tuple(y for _, y in examples)
    table = str.maketrans(" abcdefghijklmnopqrstuvwxyz", "_ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    check_batch((), table)

    for n in (0, 1, 3, 15, 16, 63, 64, 65, 271, 8192):
        a = application.unique(1, n)
        b = application.unique(2, n)
        if n:
            assert a != b
        for seed, batch in ((1, a), (2, b)):
            assert type(batch) is tuple and len(batch) == n
            assert len(set(batch)) == n
            assert batch == application.unique(seed, n)
            for item in batch:
                assert type(item) is str and 1 <= len(item) <= 96
                assert item.isascii() and item.isprintable()
            check_batch(batch, table)

    mixed = a[::29] + b[::31]
    check_batch(mixed[::-1], table)
    check_batch(a[1::2] + a[::2], table)
    check_batch((a[7],) * 8192, table)
    check_batch(mixed[:5] * 139, table)
    check_batch(mixed[:8] * 2 + mixed[8:], table)
    check_batch(mixed[:16] + mixed[:2] * 237, table)
    check_batch((mixed[0],) + mixed[2:5] + (mixed[0],), table)
    print("Generation, scalar conversion and ordered batch checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
