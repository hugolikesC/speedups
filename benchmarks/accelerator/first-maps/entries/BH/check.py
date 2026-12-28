"""Check generation and compare both implementations with a field parser."""

import application as app


def reference(item):
    accession, light, view, take = item.decode("ascii").split("|")
    collection, year, serial = accession.split(".")
    assert len(collection) == 2 and collection.isalpha() and collection.isupper()
    assert len(year) == len(serial) == 4 and year.isdigit() and serial.isdigit()
    assert 1962 <= int(year) <= 2025 and 1 <= int(serial) <= 8192
    assert len(take) == 3 and take[0] == "#" and 1 <= int(take[1:]) <= 8
    for phrase in (light, view):
        assert all(word.isalpha() for word in phrase.split(" "))
    words = "-".join(light.split()).lower(), "-".join(view.split()).lower()
    stem = f"{collection.lower()}-{year}-{serial}"
    return "/".join((stem, *words, f"t{int(take[1:]):02d}")).encode("ascii")


def compare(items):
    expected = tuple(reference(item) for item in items)
    simple = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple
    for results in (simple, actual):
        assert all(type(key) is bytes and len(key) <= 128 for key in results)
        assert results == expected


def sample(seed):
    full = app.unique(seed, 8192)
    assert type(full) is tuple and len(full) == len(set(full)) == 8192
    assert full == app.unique(seed, 8192)
    for item in full:
        assert type(item) is bytes and 1 <= len(item) <= 96
        assert all(32 <= byte <= 126 for byte in item)
    for n in (0, 1, 2, 17, 255, 256, 513):
        small = app.unique(seed, n)
        assert type(small) is tuple and len(small) == len(set(small)) == n
        assert small == app.unique(seed, n) == full[:n]
        compare(small)
    compare(full)
    return full


def main():
    name = app.label()
    assert type(name) is str and 1 <= len(name) <= 60 and "|" not in name
    assert name.isascii() and name.isprintable()
    examples = (
        (b"PA.2020.0580|Diffuse|Back|#01", b"pa-2020-0580/diffuse/back/t01"),
        (b"TX.1999.0045|Cross Polarized|Corner Detail|#08",
         b"tx-1999-0045/cross-polarized/corner-detail/t08"),
        (b"PR.1962.8192|Raking Light|Left Edge|#03",
         b"pr-1962-8192/raking-light/left-edge/t03"),
    )
    for record, key in examples:
        assert reference(record) == app.convert(record) == key
    assert app.fast(tuple(row for row, _ in examples)) == tuple(key for _, key in examples)

    a, b = sample(1), sample(2)
    assert a != b and a[0] == examples[0][0]
    compare(())
    compare(a[1::2] + a[::2])
    mixed = a[:33] + b[71:90] + a[3:6] + b[73:88]
    compare(mixed[::-1])
    compare(mixed * 16)
    compare((a[0],) * 512)
    compare((a[0],) * 500 + (b[0],) + (a[0],) * 11)
    # Both sample windows are uniform, while nearly all other records differ.
    decoy = (a[0],) * 16 + a[1:241] + (a[0],) * 16 + b[1:241]
    compare(decoy)
    compare((a[0], b[0], a[0], a[1]) * 200)
    compare(a[:32] * 128)
    print("Generation, parsing and batch comparisons passed.")


if __name__ == "__main__":
    main()
