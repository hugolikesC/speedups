"""Verify scanner batches, packing boundaries and ordered labels."""

import application


def expected(unit):
    # Work directly in unit counts. Each shelf spans 72 consecutive serials.
    rack = unit // 288 + 1
    within = unit % 288
    if within < 72:
        level, lane = "A", within
    elif within < 144:
        level, lane = "B", 143 - within
    elif within < 216:
        level, lane = "C", within - 144
    else:
        level, lane = "D", 287 - within
    return "R%03d-%s%02d" % (rack, level, lane // 6 + 1)


def verify(items):
    direct = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple
    assert result == direct == tuple(map(expected, items))
    for labels in (direct, result):
        assert all(type(code) is str and 0 < len(code) <= 128 for code in labels)


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    examples = (
        (0, "R001-A01"), (5, "R001-A01"), (6, "R001-A02"),
        (71, "R001-A12"), (72, "R001-B12"), (143, "R001-B01"),
        (144, "R001-C01"), (216, "R001-D12"), (287, "R001-D01"),
        (288, "R002-A01"), (287712, "R1000-A01"), (10**12, "R3472222223-A11"),
    )
    for unit, code in examples:
        assert application.convert(unit) == code
    assert application.fast(tuple(unit for unit, _ in examples)) == tuple(
        code for _, code in examples
    )
    verify(())
    verify((71,) * 6)
    verify((72,) * 100)
    verify(tuple(range(576)))
    for n in (0, 1, 6, 7, 19, 47, 48, 288, 8192):
        for seed in (1, 2):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
            assert items == application.unique(seed, n)
            verify(items)
            verify(items[1::2] + items[::2])
    a = application.unique(1, 128)
    b = application.unique(2, 128)
    assert a != b
    mixed = a + b[::-1] + a[:34] + b[::5] + a[::-1]
    verify(mixed)
    verify(tuple(x * 288 for x in a))
    verify(mixed[::-1])


if __name__ == "__main__":
    main()
