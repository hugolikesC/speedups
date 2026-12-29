"""Check generated link targets, layout and complete batch results."""

import application as app


def printable(value):
    return type(value) is bytes and 1 <= len(value) <= 120 and min(value) >= 32 and max(value) <= 126


def roman(number):
    result = ""
    for weight, token in ((90, "XC"), (50, "L"), (40, "XL"), (10, "X"),
                          (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while number >= weight:
            number -= weight
            result += token
    return result


def reference(target):
    # Work in text, fit the complete title and fill the remaining gap in one go.
    span, volume, path = target.decode("ascii").split("|")
    first, last = map(int, span.split("-"))
    assert 1 <= first <= last <= 9999 and 1 <= int(volume) <= 99
    names = [" ".join(w.capitalize() for w in part.split("-")) for part in path.split("/")]
    text = "Vol. " + roman(int(volume)) + "  " + " / ".join(names)
    if len(text) > 54:
        while len(text) > 51:
            text = text.rsplit(" ", 1)[0]
        text = text.rstrip(" /") + "..."
    right = f"p. {first}" if first == last else f"pp. {first}-{last}"
    dots = 72 - len(text) - len(right) - 2
    assert dots >= 3
    return (text + " " + "." * dots + " " + right).encode("ascii")


def check_batch(items, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, items)))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == direct
    assert all(printable(row) and len(row) == 72 for row in actual)
    assert all(type(row) is bytes for row in direct)
    if expected is not None:
        assert actual == expected


def examples():
    raw = (
        b"0000000042|0007-0009|14|reports/body-text",
        b"0000000043|0031-0031|09|guides/sidebars",
        b"0000000044|1001-1004|49|reference-manuals/aligning-figures-across-facing-pages",
        b"0000000001|0002-0002|01|booklets/page-size-and-bleed",
    )
    expected = (
        b"Vol. XIV  Reports / Body Text " + b"." * 34 + b" pp. 7-9",
        b"Vol. IX  Guides / Sidebars " + b"." * 39 + b" p. 31",
        b"Vol. XLIX  Reference Manuals / Aligning Figures... " + b"." * 7 + b" pp. 1001-1004",
        b"Vol. I  Booklets / Page Size And Bleed " + b"." * 28 + b" p. 2",
    )
    assert app.prepare(raw[0]) == b"0007-0009|14|reports/body-text"
    assert app.make(1, 1, 1) == raw[-1:]
    check_batch(raw, expected)
    check_batch(raw[::-1] * 4, expected[::-1] * 4)
    check_batch((), ())


def generated(seed):
    pool = app.make(seed, 8192, 8192)
    targets = tuple(map(app.prepare, pool))
    rows = tuple(map(reference, targets))
    for n, k in ((0, 0), (1, 1), (32, 1), (129, 17), (257, 31), (511, 510),
                 (8192, 127), (8192, 8191), (8192, 8192)):
        raw = app.make(seed, n, k)
        assert type(raw) is tuple and raw == app.make(seed, n, k)
        assert len(raw) == len(set(raw)) == n and all(map(printable, raw))
        keys = tuple(map(app.prepare, raw))
        assert len(set(keys)) == k and all(map(printable, keys))
        assert keys == tuple(targets[i % k] for i in range(n))
        assert keys == tuple(record.split(b"|", 1)[1] for record in raw)
        expected = tuple(rows[i % k] for i in range(n))
        check_batch(raw, expected)
        check_batch(raw[1::2][::-1] + raw[::2], expected[1::2][::-1] + expected[::2])
    return pool


def main():
    label = app.label()
    assert type(label) is str and 1 <= len(label) <= 60 and "|" not in label
    assert label.isascii() and label.isprintable()
    examples()
    a, b = generated(1), generated(2)
    assert a != b and app.prepare(a[0]) != app.prepare(b[0])
    mixed = a[::2] + b[::-2] + a[:17] * 3 + b[-1:] * 17
    check_batch(mixed)
    check_batch(mixed[::-1])
    # Exercise all two-digit volume numbers and the title clipping boundary.
    targets = tuple(b"0001-9999|%02d|guides/" % v + b"abc-" * count + b"xyz"
                    for v in range(1, 100) for count in range(6, 12))
    check_batch(tuple(b"0000000050|" + t for t in targets), tuple(map(reference, targets)))
    print("All page link checks passed")


if __name__ == "__main__":
    main()
