"""Standalone correctness checks for stock record normalization."""

import application


def expected(item):
    address, quantity, unit = item.split(";")
    location, product = address.split("/")
    codes = ["".join(c for c in part if c.isalnum()).upper() for part in (location, product)]
    amount = int(quantity.replace(",", ""))
    units = {"ea": "EA", "pcs": "EA", "pk": "PK", "pack": "PK",
             "ctn": "CTN", "carton": "CTN"}
    return "|".join((*codes, str(amount), units[unit.strip().lower()]))


def check_batch(items):
    direct = tuple(map(application.convert, items))
    answers = application.fast(items)
    assert type(answers) is tuple and answers == direct
    assert all(type(s) is str and len(s) <= 128 for s in answers)


def hand():
    cases = (
        ("a-03.12.L2 / pc-001.407 ; 1,200 ; pcs", "A0312L2|PC001407|1200|EA"),
        ("b-4 / X.00 ; 0 ; CTN", "B4|X00|0|CTN"),
        ("a 19 / y-1 ; 32 ; Pack", "A19|Y1|32|PK"),
        ("C.5 / p-c.s ; 13 ; carton", "C5|PCS|13|CTN"),
        ("R5 / PaCk ; 2 ; EA", "R5|PACK|2|EA"),
        ("D-2 / carton ; 7 ; pk", "D2|CARTON|7|PK"),
        ("h/001;4;PCS", "H|001|4|EA"),
        ("k / 002 ; 3 ; CARTON", "K|002|3|CTN"),
    )
    items, targets = zip(*cases)
    assert tuple(map(application.convert, items)) == targets
    assert application.fast(items) == targets
    assert application.fast(items * 2) == targets * 2
    check_batch(items[:3] * 5)
    check_batch(items[:1] * 20)


def main():
    name = application.label()
    assert type(name) is str and name.isascii() and name.isprintable()
    assert 1 <= len(name) <= 60 and "|" not in name
    hand()
    large = []
    for seed in (1, 2):
        for n in (0, 1, 2, 7, 8, 9, 33, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == n == len(set(items))
            assert items == application.unique(seed, n)
            for item in items:
                assert type(item) is str and 1 <= len(item) <= 96
                assert item.isascii() and item.isprintable()
                result = application.convert(item)
                assert type(result) is str and result == expected(item)
            check_batch(items)
            check_batch(items[1::2] + items[::2])
            if n == 8192:
                large.append(items)
    left, right = large
    assert left != right
    mixed = left[:91] + right[127:42:-1]
    check_batch(mixed)
    check_batch(mixed + mixed[::5])
    check_batch(mixed[::-1] + mixed + mixed[::2])
    check_batch(tuple(x for x in mixed for _ in range(3)))
    check_batch(left[:4096] + right[-4096:])


if __name__ == "__main__":
    main()
