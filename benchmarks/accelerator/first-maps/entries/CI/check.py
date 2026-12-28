"""Check catalog construction and compare both paths with a field-based oracle."""

from application import convert, fast, label, unique


def expected(item):
    assert item.endswith(b")")
    heading, issue = item[:-1].split(b" (Vol. ")
    journal, column = heading.split(b": ")
    volume, number = issue.split(b", No. ")
    assert 1 <= int(volume) <= 64 and 1 <= int(number) <= 8
    words = []
    for field in (journal, column):
        for token in field.split():
            if token == b"&":
                words.append(b"and")
            else:
                words.append(bytes(c + 32 if 65 <= c <= 90 else c
                                   for c in token if c != 39))
    return b"-".join((*words, b"vol", volume, b"no", number))


def check_batch(rows):
    actual = fast(rows)
    single = tuple(map(convert, rows))
    assert type(actual) is tuple and actual == single
    for row, slug, direct in zip(rows, actual, single):
        assert type(slug) is type(direct) is bytes
        assert 0 < len(slug) <= 128 and slug == expected(row)


def catalog(seed):
    for n in (0, 1, 2, 3, 15, 63, 64, 65, 127, 128, 511, 2048, 8192):
        rows = unique(seed, n)
        assert type(rows) is tuple and len(rows) == len(set(rows)) == n
        assert rows == unique(seed, n)
        for row in rows:
            assert type(row) is bytes and 1 <= len(row) <= 96
            assert all(32 <= c <= 126 for c in row)
        check_batch(rows)
    return rows


def main():
    title = label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert "|" not in title and title.isascii() and title.isprintable()
    first, second = catalog(1), catalog(2)
    assert first != second
    examples = (
        (b"Paper & Ink: Reader's Shelf (Vol. 12, No. 7)",
         b"paper-and-ink-readers-shelf-vol-12-no-7"),
        (b"The Maker's Desk: Editor's Note (Vol. 62, No. 8)",
         b"the-makers-desk-editors-note-vol-62-no-8"),
        (b"TYPE: Q & A (Vol. 8, No. 1)", b"type-q-and-a-vol-8-no-1"),
        (b"Line & Form: Tools & Materials (Vol. 5, No. 1)",
         b"line-and-form-tools-and-materials-vol-5-no-1"),
    )
    for item, answer in examples:
        assert item in first or item in second
        assert convert(item) == expected(item) == answer
    small = tuple(row for row, _ in examples)
    assert fast(small) == tuple(answer for _, answer in examples)
    mixed = tuple(x for pair in zip(first[::2], second[1::2]) for x in pair)
    for batch in (
        (), small[::-1], small[:1] * 2, small[:1] * 257, small * 31,
        mixed, first[::-1], tuple(first[i * 37 % 8192] for i in range(8192)),
        mixed[:64] + small[:1] * 63, mixed[:23] * 201 + second[-9:],
        tuple(mixed[i] if i % 2 else first[0] for i in range(128)),
    ):
        check_batch(batch)
    print("Passed generation, four hand examples and 37 batch comparisons")


if __name__ == "__main__":
    main()
