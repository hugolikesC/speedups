"""Check the scan grammar and shelf levels against a delimiter-based parser."""

import application


def parse(scan):
    assert type(scan) is str and scan.isascii() and scan.isprintable()
    assert len(scan) == 18
    address, serial = scan.split("/")
    assert len(serial) == 10 and serial.isdigit()
    aisle, bin_code = address.split("-")
    assert len(aisle) == len(bin_code) == 3
    assert aisle[0] in "ABCDEFGH"
    assert aisle[1:].isdigit() and 1 <= int(aisle[1:]) <= 30
    assert bin_code[1:].isdigit() and 1 <= int(bin_code[1:]) <= 24
    letter = bin_code[0]
    return "ABCDEF"["abcdefABCDEF".index(letter) % 6]


def compare(scans):
    expected = tuple(map(parse, scans))
    singles = tuple(map(application.convert, scans))
    batch = application.fast(scans)
    assert type(batch) is tuple and len(batch) == len(scans)
    for reply in (singles, batch):
        assert all(type(code) is str and len(code) == 1 for code in reply)
        assert reply == expected
    return batch


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    examples = ("A03-b17/0123456789", "H30-F24/9999999999",
                "D14-a01/0000000000", "C07-D03/1234567890")
    assert compare(examples) == ("B", "F", "A", "D")
    assert compare(()) == ()
    assert compare(examples[:1] * 7) == ("B",) * 7

    for n in (0, 1, 17, 145, 8192):
        left, right = (application.unique(seed, n) for seed in (1, 2))
        for seed, scans in ((1, left), (2, right)):
            assert type(scans) is tuple and len(scans) == len(set(scans)) == n
            assert scans == application.unique(seed, n)
            compare(scans)
        if n:
            assert left != right
    assert set(compare(left)) == set("ABCDEF")
    compare(left[::-1])
    compare(right[1::2] + right[::2])
    mixed = left[::137] + right[::-149] + examples + left[::137]
    compare(mixed * 3)
    compare(examples)
    print("Packing slip checks passed")


if __name__ == "__main__":
    main()
