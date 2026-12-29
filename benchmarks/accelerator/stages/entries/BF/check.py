"""Check the label cycle and the physical wiring path without external data."""

import application


def compare(items):
    labels = tuple(map(application.prepare, items))
    assert all(type(v) is str and v.isascii() and v.isprintable()
               and 1 <= len(v) <= 120 for v in labels)
    expected = tuple(map(application.finish, labels))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    for values in (expected, actual):
        assert all(type(x) is int and 0 <= x < 16384 for x in values)
    return labels


def hand():
    visits = application.make(1, 4, 2)
    assert visits == (16385, 32898, 49153, 65666)
    assert compare(visits) == ("1,0", "2,1", "1,0", "2,1")
    assert application.fast(visits) == (1, 253, 1, 253)
    cases = ((0, "0,0", 0), (127, "127,0", 127), (128, "0,1", 255),
             (255, "127,1", 128), (256, "0,2", 256), (196741, "5,1", 250),
             (16383, "127,127", 16256), (10**15 - 1, "127,127", 16256),
             (10**15, "0,0", 0))
    for record, label, key in cases:
        assert application.prepare(record) == label
        assert application.finish(label) == key
    records = tuple(record for record, _, _ in cases)
    assert application.fast(records) == tuple(key for _, _, key in cases)
    compare(records[::-1] + records + records[:3])
    compare(())


def wire_path():
    # Walk in physical order and require consecutive keys across every row turn.
    records = []
    for y in range(128):
        columns = range(127, -1, -1) if y % 2 else range(128)
        for x in columns:
            record = 16384 * (len(records) + 1) + 128 * y + x
            assert application.prepare(record) == "%d,%d" % (x, y)
            records.append(record)
    assert application.fast(tuple(records)) == tuple(range(16384))
    compare(tuple(records))


def generated():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    sizes = ((0, 0), (1, 1), (3, 2), (32, 1), (127, 64), (129, 17),
             (512, 512), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192))
    for seed in (1, 2):
        pool = tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        for n, k in sizes:
            items = application.make(seed, n, k)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert all(type(x) is int and 0 <= x <= 10**15 for x in items)
            assert all(x // 16384 == seed + i for i, x in enumerate(items))
            assert items == application.make(seed, n, k)
            labels = compare(items)
            assert len(set(labels)) == k
            assert all(value == pool[i % k] for i, value in enumerate(labels))
            compare(items[1::2] + items[::2])
    left = application.make(1, 513, 17)
    right = application.make(2, 513, 17)
    assert left != right
    mixed = tuple(v for pair in zip(left, right[::-1]) for v in pair)
    compare(mixed + left[:20] + mixed[::-1] + right * 2)


if __name__ == "__main__":
    hand()
    wire_path()
    generated()
