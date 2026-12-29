"""Check the page label contract and the ordering that the labels encode."""

import application as app


def printable(value):
    assert type(value) is str and 1 <= len(value) <= 120
    assert value.isascii() and value.isprintable()


def interpret(reference):
    title, volume, issue, page = reference.split("/")
    words = title.split()
    if len(words) > 1 and words[0].lower() in {"the", "an", "a"}:
        title = " ".join(words[1:]) + ", " + words[0]
    else:
        title = " ".join(words)
    return title.upper(), int(volume), int(issue), int(page)


def check_batch(rows, expected=None):
    direct = tuple(map(app.finish, map(app.prepare, rows)))
    actual = app.fast(rows)
    assert type(actual) is tuple and actual == direct
    if expected is not None:
        assert actual == expected
    for value in direct:
        printable(value)
    for value in actual:
        printable(value)
    return actual


def hand():
    cases = (
        ("note-1|The  Folded Sheet/2/4/10", "FOLDED SHEET, THE  Vol 002 No 04 p. 0010"),
        ("note-2|The  Folded Sheet/2/4/9", "FOLDED SHEET, THE  Vol 002 No 04 p. 0009"),
        ("note-3|The  Folded Sheet/1/12/19", "FOLDED SHEET, THE  Vol 001 No 12 p. 0019"),
        ("note-4| an ink atlas /10/3/702", "INK ATLAS, AN  Vol 010 No 03 p. 0702"),
        ("note-5|A Pattern Book/8/6/31", "PATTERN BOOK, A  Vol 008 No 06 p. 0031"),
        ("note-6|THE/3/09/0042", "THE  Vol 003 No 09 p. 0042"),
        ("note-7|Art Books/1/1/1", "ART BOOKS  Vol 001 No 01 p. 0001"),
        ("note-8|Art/999/99/9999", "ART  Vol 999 No 99 p. 9999"),
        ("note-9|The  Folded Sheet/2/4/9", "FOLDED SHEET, THE  Vol 002 No 04 p. 0009"),
    )
    rows, expected = zip(*cases)
    assert app.prepare(rows[0]) == "The  Folded Sheet/2/4/10"
    labels = check_batch(rows, expected)
    assert labels[2] < labels[1] < labels[0]
    assert labels[7] < labels[6]
    check_batch(rows[::-1] + rows, expected[::-1] + expected)


def catalogue(seed):
    source = app.make(seed, 8192, 8192)
    pool = tuple(map(app.prepare, source))
    assert len(set(pool)) == 8192
    keys = tuple(map(interpret, pool))
    labels = check_batch(source)
    for key, text in zip(keys, labels):
        title, volume, issue, page = key
        assert text == f"{title}  Vol {volume:03d} No {issue:02d} p. {page:04d}"
    positions = range(len(pool))
    assert sorted(positions, key=labels.__getitem__) == sorted(positions, key=keys.__getitem__)

    for n, k in ((0, 0), (1, 1), (32, 1), (35, 8), (129, 17), (201, 200),
                 (8192, 127), (8192, 8192)):
        rows = app.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n == len(set(rows))
        assert rows == app.make(seed, n, k)
        assert len({row.partition("|")[0] for row in rows}) == n
        references = tuple(map(app.prepare, rows))
        assert len(set(references)) == k
        for i, (row, value) in enumerate(zip(rows, references)):
            printable(row)
            printable(value)
            assert value == row.split("|", 1)[1] == pool[i % k]
        check_batch(rows)
        check_batch(rows[1::2] + rows[::2][::-1])
    return source


def main():
    name = app.label()
    printable(name)
    assert len(name) <= 60 and "|" not in name
    hand()
    left, right = catalogue(1), catalogue(2)
    assert left != right and app.prepare(left[0]) != app.prepare(right[0])
    mixed = right[::5] + left[::3] + right[::5][::-1]
    check_batch(mixed)
    check_batch((left[0],) * 33)
    check_batch((right[2], left[2], left[2], right[2]) * 29)
    check_batch((), ())


if __name__ == "__main__":
    main()
