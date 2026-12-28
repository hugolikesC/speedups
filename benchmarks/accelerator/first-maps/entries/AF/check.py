"""Check periodical filing keys without any external catalogue."""

import application


def compare(items, expected=None):
    direct = tuple(map(application.convert, items))
    if expected is not None:
        assert direct == expected
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    assert all(type(x) is str and len(x) <= 128 for x in direct)
    assert all(type(x) is str for x in actual)


def roman(number):
    result = ""
    for value, letters in ((90, "XC"), (50, "L"), (40, "XL"), (10, "X"),
                           (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        count, number = divmod(number, value)
        result += letters * count
    return result


def hand():
    items = (
        "THE COBALT HILL  BOOK JOURNAL, Vol. XLIX, No. 9",
        "Theatre Review, Vol. I, No. 12",
        "Drift Vale Arts Review, Vol. XC, No. 1",
        "The  Elm Reach Garden Notes, Vol. XCIX, No. 10",
        "Drift Vale Arts Review, Vol. IV, No. 2",
    )
    answers = (
        "cobalt hill book journal / 49.09",
        "theatre review / 01.12",
        "drift vale arts review / 90.01",
        "elm reach garden notes / 99.10",
        "drift vale arts review / 04.02",
    )
    compare(items, answers)
    compare(items[:1] * 15, answers[:1] * 15)
    compare((), ())
    # Independent greedy spelling covers all subtractive and whole tens cases.
    rows = tuple(f"The Glass Fen Review, Vol. {roman(v)}, No. {i}"
                 for v in range(1, 100) for i in (1, 9, 10, 12))
    expected = tuple(f"glass fen review / {v:02d}.{i:02d}"
                     for v in range(1, 100) for i in (1, 9, 10, 12))
    compare(rows, expected)


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand()
    catalogues = []
    for seed in (1, 2):
        for n in (0, 1, 2, 17, 64, 129, 511, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert all(type(r) is str and 1 <= len(r) <= 96 and
                       r.isascii() and r.isprintable() for r in rows)
            assert rows == application.unique(seed, n)
            compare(rows)
            compare(rows[1::2] + rows[::2][::-1])
        catalogues.append(rows)

    left, right = catalogues
    assert left != right
    mixed = left[:85] + right[130:25:-1] + left[::37] + right[:40] * 3
    compare(mixed)
    compare(mixed[::-1] + mixed)


if __name__ == "__main__":
    main()
