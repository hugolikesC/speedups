"""Independent parcel routing, generation and first-batch checks."""

from math import ceil

import application


def _reference(item):
    profile, number = item.decode("ascii").split(" ")
    assert len(number) == 14 and number[0] == "P" and number[1:].isdigit()
    dims, mass = profile.split("/")
    fields = dims.split("x")
    assert all(len(field) == 2 and field.isdigit() for field in fields)
    assert len(mass) == 5 and mass.isdigit()
    short, middle, long = sorted(map(int, fields))
    assert short > 0 and int(mass) > 0
    girth = 2 * (short + middle)
    if long > 75 or long + girth > 200:
        lane = "CART"
    elif long > 45 or long + girth > 130:
        lane = "BELT"
    else:
        lane = "BIN"
    dimensional_grams = ceil(short * middle * long / 5)
    band = ceil(max(dimensional_grams, int(mass)) / 500)
    return profile, lane + "-" + str(band).zfill(3)


def _batch(items):
    saved = tuple(list(items))
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    for answer, direct in zip(actual, expected):
        assert type(answer) is type(direct) is str
        assert answer == direct and answer.isascii() and answer.isprintable()
        assert 1 <= len(answer) <= 120
    assert saved == items
    return actual


def _hand():
    examples = (
        ("30x20x10/01200", "BIN-003"),
        ("30x20x10/01500", "BIN-003"),
        ("30x20x10/01501", "BIN-004"),
        ("40x30x15/03600", "BIN-008"),
        ("40x30x16/03840", "BELT-008"),
        ("45x20x20/03601", "BIN-008"),
        ("46x20x20/03601", "BELT-008"),
        ("25x70x40/16001", "BELT-033"),
        ("25x70x41/16001", "CART-033"),
        ("75x10x10/01500", "BELT-003"),
        ("76x10x10/01500", "CART-004"),
        ("99x99x99/99999", "CART-389"),
        ("01x01x01/00001", "BIN-001"),
        ("01x01x01/99999", "BIN-200"),
    )
    items = tuple(spec.encode("ascii") + b" P%013d" % i
                  for i, (spec, _) in enumerate(examples, 1))
    for item, (spec, tag) in zip(items, examples):
        assert application.prepare(item) == spec
        assert application.finish(spec) == tag
        assert _reference(item) == (spec, tag)
    assert _batch(items) == tuple(tag for _, tag in examples)
    assert _batch(()) == ()

    # All accessible half-kilogram boundaries for a small box.
    masses = tuple(500 * i + d for i in range(1, 200) for d in (-1, 0, 1))
    boundary = tuple(b"10x10x10/%05d P%013d" % (g, g) for g in masses)
    assert _batch(boundary) == tuple(_reference(row)[1] for row in boundary)


def _cutoffs():
    # Rotate the sides and compare masses just below, at and above the
    # volume-based limit, including cartons too large to reach that limit.
    records = []
    for a, b, c in ((25, 10, 10), (26, 10, 10), (40, 30, 15), (40, 30, 16),
                    (70, 25, 40), (75, 75, 88), (75, 75, 89), (99, 99, 99)):
        limit = 500 * ceil(a * b * c / 2500)
        for x, y, z in ((a, b, c), (b, c, a), (c, a, b)):
            for mass in (1, limit - 1, limit, limit + 1, 99999):
                if mass <= 99999:
                    records.append(b"%02dx%02dx%02d/%05d P%013d" %
                                   (x, y, z, mass, len(records) + 1))
    batch = tuple(reversed(records))
    assert _batch(batch) == tuple(_reference(row)[1] for row in batch)


def _seed(seed):
    pool = application.make(seed, 8192, 8192)
    reference = tuple(map(application.prepare, pool))
    for n, k in ((0, 0), (1, 1), (32, 1), (31, 7), (129, 17), (131, 65),
                 (513, 512), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and len(items) == len(set(items)) == n
        assert items == application.make(seed, n, k)
        prepared = tuple(map(application.prepare, items))
        assert len(set(prepared)) == k
        answers = _batch(items)
        for i, (item, spec, tag) in enumerate(zip(items, prepared, answers)):
            assert type(item) is bytes and 1 <= len(item) <= 120
            assert all(32 <= c <= 126 for c in item)
            assert type(spec) is str and spec.isascii() and spec.isprintable()
            assert 1 <= len(spec) <= 120 and spec == reference[i % k]
            assert (spec, tag) == _reference(item)
        order = items[1::2][::-1] + items[::2]
        assert _batch(order) == answers[1::2][::-1] + answers[::2]
    return pool


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    _hand()
    _cutoffs()
    a, b = _seed(1), _seed(2)
    assert set(a).isdisjoint(b)
    assert application.prepare(a[0]) != application.prepare(b[0])
    mixed = tuple(x for pair in zip(a[:177], b[-177:]) for x in pair)
    saved = _batch(mixed)
    assert _batch((a[0],) * 257) == (saved[0],) * 257
    assert _batch(mixed[::-1] + mixed) == saved[::-1] + saved
    print("PASS parcel profiles, routing, boundary cases and mixed batches")


if __name__ == "__main__":
    main()
