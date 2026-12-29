"""Independent checks for the supplier code, path conversion and batch order."""

import application


def _text(value, limit):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def _reference(code):
    # An eighth-inch ruler supplies an independent rendering of each side.
    ticks = ("", "1/8", "1/4", "3/8", "1/2", "5/8", "3/4", "7/8")
    texture = ("Smooth", "Pebbled", "Linen", "Suede")[int(code[0])]
    face = ("White", "Ivory", "Sand", "Stone", "Black", "Navy", "Sage", "Rust")[int(code[1])]
    sides = []
    for field in sorted((code[2:5], code[5:8])):
        size = int(field)
        assert 1 <= size <= 999
        whole = str(size // 8) if size >= 8 else ""
        sides.append((whole + " " + ticks[size % 8]).strip())
    return " > ".join(("Window mats", texture, face, " x ".join(sides) + " in"))


def _batch(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    for value in result:
        _text(value, 120)


def _hand():
    cases = (
        (400_640_000_042, "00040064", "Window mats > Smooth > White > 5 x 8 in"),
        (120_680_880_000_042, "12068088", "Window mats > Pebbled > Sand > 8 1/2 x 11 in"),
        (370_910_700_000_000, "37091070", "Window mats > Suede > Rust > 8 3/4 x 11 3/8 in"),
        (370_700_919_999_999, "37070091", "Window mats > Suede > Rust > 8 3/4 x 11 3/8 in"),
        (210_770_770_000_002, "21077077", "Window mats > Linen > Ivory > 9 5/8 x 9 5/8 in"),
        (10_070_000_000, "00001007", "Window mats > Smooth > White > 1/8 x 7/8 in"),
        (379_999_999_999_999, "37999999", "Window mats > Suede > Rust > 124 7/8 x 124 7/8 in"),
    )
    for item, code, answer in cases:
        assert application.prepare(item) == code
        assert application.finish(code) == _reference(code) == answer
    records = tuple(item for item, _, _ in cases)
    assert application.fast(records) == tuple(answer for _, _, answer in cases)
    _batch(records[::-1] + records + records[1:4] * 5)
    # Changing only the listing number must leave the assigned category intact.
    listings = (120_680_880_000_000, 120_680_889_999_999)
    assert application.fast(listings) == (cases[1][2], cases[1][2])
    _batch(())
    _batch((records[0],))


def _pool(seed):
    sizes = ((0, 0), (1, 1), (32, 1), (32, 31), (129, 17),
             (257, 63), (809, 193), (8192, 127), (8192, 8192))
    full = application.make(seed, 8192, 8192)
    pool = tuple(map(application.prepare, full))
    assert len(set(pool)) == 8192
    for n, k in sizes:
        records = application.make(seed, n, k)
        assert type(records) is tuple and len(records) == n
        assert records == application.make(seed, n, k)
        assert all(type(item) is int and 0 <= item <= 10**15 for item in records)
        assert len(set(records)) == n
        codes = tuple(map(application.prepare, records))
        assert len(set(codes)) == k
        for i, code in enumerate(codes):
            _text(code, 120)
            assert code == pool[i % k] == f"{records[i]:015d}"[:8]
            value = application.finish(code)
            _text(value, 120)
            assert value == _reference(code)
        _batch(records)
        _batch(records[1::2] + records[::2])
        _batch(records[::-1])
    return full


def main():
    name = application.label()
    _text(name, 60)
    assert "|" not in name
    _hand()
    a = _pool(1)
    b = _pool(2)
    assert a != b
    mixed = tuple(x for pair in zip(a[::8], b[7::8]) for x in pair)
    _batch(mixed + a[:4] * 27 + mixed[::-1])
    _batch((a[0], b[0], a[-1]) * 73)
    _batch(application.make(1, 129, 17))


if __name__ == "__main__":
    main()
