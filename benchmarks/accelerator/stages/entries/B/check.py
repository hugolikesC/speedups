"""Check the cut-list generator and an independent inch-first conversion."""

import application as app


def reference(mm):
    # Take whole inches first, then round only the remaining tenths of a mm.
    inches, rest = divmod(mm * 10, 254)
    numerator = (rest * 16 + 127) // 254
    if numerator == 16:
        inches += 1
        numerator = 0
    feet, inches = divmod(inches, 12)
    words = [str(feet), "ft"] if feet else []
    if inches or not numerator:
        words.append(str(inches))
    if numerator:
        denominator = 16
        while numerator % 2 == 0:
            numerator //= 2
            denominator //= 2
        words.append(f"{numerator}/{denominator}")
    return " ".join(words + ["in"])


def check_text(text):
    assert type(text) is str and 1 <= len(text) <= 120
    assert text.isascii() and text.isprintable()


def compare(items):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    result = app.fast(items)
    assert all(type(value) is str for value in direct)
    assert type(result) is tuple and result == direct
    for text in result:
        check_text(text)
    return result


def examples():
    cases = (
        (1, "1/16 in"), (2, "1/16 in"), (6, "1/4 in"),
        (38, "1 1/2 in"), (254, "10 in"), (304, "11 15/16 in"),
        (305, "1 ft 0 in"), (306, "1 ft 1/16 in"), (381, "1 ft 3 in"),
        (1000, "3 ft 3 3/8 in"), (2440, "8 ft 1/16 in"),
        (3048, "10 ft 0 in"), (9999, "32 ft 9 11/16 in"),
    )
    records = tuple(f"ORDER=1 PART={i} MM={mm:04d}" for i, (mm, _) in enumerate(cases, 1))
    assert tuple(map(app.prepare, records)) == tuple(mm for mm, _ in cases)
    assert compare(records) == tuple(text for _, text in cases)
    assert compare(()) == ()
    for start in (1, 5001):
        lengths = range(start, min(10000, start + 5000))
        rows = tuple(f"ORDER=2 PART={i} MM={mm:04d}"
                     for i, mm in enumerate(lengths, 1))
        assert compare(rows) == tuple(reference(mm) for mm in lengths)


def generated(seed):
    pool = app.make(seed, 8192, 8192)
    base = tuple(int(line.split("MM=")[1]) for line in pool)
    for n, k in ((0, 0), (1, 1), (32, 1), (45, 13), (129, 17),
                 (513, 512), (8192, 127), (8192, 8192)):
        items = app.make(seed, n, k)
        assert type(items) is tuple and len(items) == n
        assert items == app.make(seed, n, k)
        assert len(set(items)) == n
        prepared = tuple(map(app.prepare, items))
        assert len(set(prepared)) == k
        for i, (raw, value) in enumerate(zip(items, prepared)):
            check_text(raw)
            assert type(value) is int and 1 <= value <= 9999
            assert raw.endswith(f"MM={value:04d}")
            assert value == base[i % k]
        compare(items)
    return pool


def main():
    label = app.label()
    check_text(label)
    assert len(label) <= 60 and "|" not in label
    examples()
    a, b = generated(1), generated(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    saved = compare(a[::-1])
    compare(b[1::2] + b[::2])
    mixed = a[:37] + b[12:63] + a[:37][::-1]
    compare(mixed * 3)
    compare((a[-1],) * 59)
    assert saved == tuple(reference(app.prepare(x)) for x in reversed(a))


if __name__ == "__main__":
    main()
