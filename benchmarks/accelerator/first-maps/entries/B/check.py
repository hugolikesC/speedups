"""Check the label catalogue, individual references and ordered exports."""

import application as app


def reference(style):
    words = (word.casefold() for part in style.split("/") for word in part.split())
    return "var(--" + "-".join(words) + ")"


def check_batch(items):
    expected = tuple(map(app.convert, items))
    actual = app.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(value) is str and 0 < len(value) <= 128 for value in actual)
    return actual


def catalogue(seed, count):
    styles = app.unique(seed, count)
    assert type(styles) is tuple and len(styles) == count
    assert len(set(styles)) == count and styles == app.unique(seed, count)
    for style in styles:
        assert type(style) is str and 1 <= len(style) <= 96
        assert style.isascii() and style.isprintable()
        actual = app.convert(style)
        assert type(actual) is str and actual == reference(style)
    check_batch(styles)
    return styles


def main():
    label = app.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    examples = (
        ("Serif/Card Heading/Bold Italic/18px", "var(--serif-card-heading-bold-italic-18px)"),
        ("Mono/Caption/Regular Roman/11px", "var(--mono-caption-regular-roman-11px)"),
        ("Slab/Button Label/Extra Bold Roman/42px",
         "var(--slab-button-label-extra-bold-roman-42px)"),
    )
    for style, expected in examples:
        assert app.convert(style) == expected
        assert check_batch((style,)) == (expected,)
    mixed = tuple(style for style, _ in examples) * 8
    assert check_batch(mixed) == tuple(result for _, result in examples) * 8
    assert check_batch(()) == ()

    for n in (0, 1, 7, 8, 9, 64, 127, 128, 129, 8192):
        first = catalogue(1, n)
        second = catalogue(2, n)
        if n:
            assert first != second

    first = app.unique(1, 8192)
    second = app.unique(2, 8192)
    saved = check_batch(first[::-1])
    check_batch(second[1::2] + second[::2])
    for count in (8, 9):
        check_batch(first[:count] + first[:count][::-1])
    check_batch((first[-1],) * 8192)
    check_batch((first[:11] + second[24:37]) * 100)
    check_batch(first[:126] + (first[0], first[0]))
    # A regular sample can miss every repeated name. Both paths must agree.
    interleaved = tuple(s for x in first[:128] for s in (x, second[-1]))
    check_batch(interleaved)
    assert saved == tuple(map(reference, first[::-1]))


if __name__ == "__main__":
    main()
