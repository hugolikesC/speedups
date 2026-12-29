"""Deterministic checks for stock records, categories and complete paths."""

import application


def check_batch(items, expected=None):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    fast = application.fast(items)
    assert type(fast) is tuple and len(fast) == len(items)
    for a, b in zip(direct, fast):
        assert type(a) is type(b) is str
        assert 1 <= len(a) <= 120 and a.isascii() and a.isprintable()
    assert fast == direct
    if expected is not None:
        assert direct == expected


def hand():
    examples = (
        (b"0000,L00000001,F6924", 0, "Frames > Flat > Matte black > 20 x 20 cm"),
        (b"3314,L00000001,F4102", 3314, "Frames > Box > Oak > 25 x 40 cm"),
        (b"0029,L00000001,F6157", 29, "Frames > Flat > Matte black > 30 x 65 cm"),
        (b"9999,L00000001,F3847", 9999, "Frames > Ornate > Red > 65 x 65 cm"),
    )
    for item, number, path in examples:
        assert application.prepare(item) == number
        assert application.finish(number) == path
    rows = tuple(row[0] for row in examples)
    answers = tuple(row[2] for row in examples)
    check_batch(rows + rows[::-1], answers + answers[::-1])
    # Mix two lots, reversing the dimensions while holding the style fixed
    # and changing the style while holding the dimensions fixed.
    check_batch(
        (rows[1], b"3341,L00000002,F4494", b"1214,L00000001,F2402",
         b"1241,L00000002,F1794", b"3314,L00000002,F0145"),
        (answers[1], "Frames > Box > Oak > 40 x 25 cm",
         "Frames > Bevelled > Walnut > 25 x 40 cm",
         "Frames > Bevelled > Walnut > 40 x 25 cm", answers[1]),
    )
    check_batch((), ())


def generated(seed, n, k, pool):
    rows = application.make(seed, n, k)
    assert type(rows) is tuple and len(rows) == n
    assert application.make(seed, n, k) == rows
    assert len(set(rows)) == n
    prepared = tuple(map(application.prepare, rows))
    assert len(set(prepared)) == k
    for i, (item, value) in enumerate(zip(rows, prepared)):
        assert type(item) is bytes and 1 <= len(item) <= 120
        assert all(32 <= byte <= 126 for byte in item)
        assert type(value) is int and 0 <= value < 10000
        assert value == pool[i % k]
        assert item == b"%04d,L%08X,F%04d" % (value, seed, i + 1)
    check_batch(rows)
    check_batch(rows[1::2] + rows[::2][::-1])
    return rows


def entire_catalogue():
    # Read individual digits from the stock field independently of divmod.
    profiles = "Flat Bevelled Cove Box Rounded Stepped Fluted Reeded Floating Ornate".split()
    surfaces = "Matte black,White,Walnut,Oak,Maple,Gold,Silver,Bronze,Blue,Red".split(",")
    sizes = ("20", "25", "30", "35", "40", "45", "50", "55", "60", "65")
    for start in (0, 5000):
        rows = []
        expected = []
        for j in range(5000):
            item = b"%04d,L00000002,F%04d" % (start + j, j + 1)
            p, s, w, h = (byte - 48 for byte in item[:4])
            dimensions = sizes[w] + " x " + sizes[h] + " cm"
            rows.append(item)
            expected.append(" > ".join(("Frames", profiles[p], surfaces[s], dimensions)))
        check_batch(tuple(rows), tuple(expected))


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    entire_catalogue()
    pools = {
        seed: tuple(map(application.prepare, application.make(seed, 8192, 8192)))
        for seed in (1, 2)
    }
    for n, k in ((0, 0), (1, 1), (32, 1), (19, 6), (129, 17),
                 (257, 256), (8192, 127), (8192, 8192)):
        a = generated(1, n, k, pools[1])
        b = generated(2, n, k, pools[2])
        if n:
            assert a != b
        interleaved = tuple(x for pair in zip(a[:128], b[:128]) for x in pair)
        check_batch(interleaved + a[-3:] * 3 + interleaved[::-1])


if __name__ == "__main__":
    main()
