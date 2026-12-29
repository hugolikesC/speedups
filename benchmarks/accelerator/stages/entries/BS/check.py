"""Check the category format, modular assignment and complete display labels."""

import application


def _printable(text):
    assert type(text) is str and text.isascii() and text.isprintable()
    assert 1 <= len(text) <= 120


def _reference(item):
    # Spell the three names word by word. Convert mm by shifting the decimal
    # point one place, independently of the production integer arithmetic.
    category, number = item.split("#")
    assert number.startswith("P") and len(number) == 14 and number[1:].isdigit()
    names, dimensions = category.split("@")
    parts = []
    for name in names.split(">"):
        words = name.split("-")
        assert all(w.isalpha() and w.islower() for w in words)
        parts.append(" ".join(w.capitalize() for w in words))
    assert len(parts) == 3
    lengths = []
    for mm in dimensions.split("x"):
        assert mm.isdigit() and not mm.startswith("0")
        cm = mm[:-1] or "0"
        if mm[-1] != "0":
            cm += "." + mm[-1]
        lengths.append(cm)
    assert len(lengths) == 2
    parts.append(" x ".join(lengths) + " cm")
    return category.encode("ascii"), " > ".join(parts)


def _compare(items):
    expected = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    assert type(actual) is tuple and len(actual) == len(items)
    for a, b in zip(actual, expected):
        _printable(a)
        _printable(b)
        assert a == b
    return actual


def _hand():
    raw = ("fine-lines>navy-blue>matte-paper@297x420#P0000000000001",
           "open-circles>deep-teal>foam-board@400x300#P0000000000002",
           "fine-lines>navy-blue>matte-paper@594x841#P0000000000003",
           "fine-lines>navy-blue>matte-paper@297x420#P0000000000004",
           "open-circles>deep-teal>foam-board@300x400#P0000000000005")
    assert application.prepare(raw[0]) == b"fine-lines>navy-blue>matte-paper@297x420"
    assert application.prepare(raw[0]) == application.prepare(raw[3])
    assert _compare(raw) == (
        "Fine Lines > Navy Blue > Matte Paper > 29.7 x 42 cm",
        "Open Circles > Deep Teal > Foam Board > 40 x 30 cm",
        "Fine Lines > Navy Blue > Matte Paper > 59.4 x 84.1 cm",
        "Fine Lines > Navy Blue > Matte Paper > 29.7 x 42 cm",
        "Open Circles > Deep Teal > Foam Board > 30 x 40 cm",
    )


def _generated(seed):
    full = application.make(seed, 8192, 8192)
    canonical = tuple(map(application.prepare, full))
    assert len(set(canonical)) == 8192
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (255, 254),
                 (513, 64), (8192, 127), (8192, 8192)):
        raw = application.make(seed, n, k)
        assert type(raw) is tuple and len(raw) == n == len(set(raw))
        assert len({x.partition("#")[2] for x in raw}) == n
        assert raw == application.make(seed, n, k)
        prepared = tuple(map(application.prepare, raw))
        assert len(set(prepared)) == k
        results = _compare(raw)
        for i, item in enumerate(raw):
            _printable(item)
            key = prepared[i]
            assert type(key) is bytes and 1 <= len(key) <= 120
            assert key == canonical[i % k]
            assert (key, results[i]) == _reference(item)
        assert _compare(raw[::-1]) == results[::-1]
    return full


def main():
    name = application.label()
    _printable(name)
    assert len(name) <= 60 and "|" not in name
    _hand()
    assert _compare(()) == ()
    a, b = _generated(1), _generated(2)
    assert a != b and application.prepare(a[0]) != application.prepare(b[0])
    _compare(a[1::2] + a[::2])
    # Pair different print IDs with identical categories across seeds.
    other = {application.prepare(item): item for item in b}
    mixed = tuple(record for x in a[::11] for record in (x, other[application.prepare(x)]))
    _compare(mixed + mixed[::-1] + a[:11] * 4 + b[-1:] * 17)
    _hand()
    print("PASS explicit labels, two full category sets, residues, permutations and mixed IDs")


if __name__ == "__main__":
    main()
