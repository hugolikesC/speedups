"""Check the printed tag format, generation and complete routing results."""

import re

import application


def _compare(tags):
    actual = application.fast(tags)
    assert type(actual) is tuple
    assert all(type(value) is str and len(value) == 1 for value in actual)
    assert actual == tuple(map(application.convert, tags))
    assert actual == tuple(tag.partition("-")[0][:-2] for tag in tags)


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title

    sample = ("P64-BL-131072", "A01-BN-000001", "J27-SH-001203", "P64-BL-131072")
    assert application.fast(sample) == ("P", "A", "J", "P")
    assert application.convert("B09-RK-017855") == "B"
    assert application.unique(1, 2) == ("A01-BN-000001", "P47-BL-000001")
    assert application.unique(2, 2) == ("B01-BN-000001", "A48-BL-000001")
    _compare(sample)
    _compare(())

    pattern = re.compile(r"([A-P])([0-9]{2})-(BN|TB|LT|SG|RK|FT|SH|BL)-([0-9]{6})")
    large = []
    for seed in (1, 2):
        for n in (0, 1, 7, 65, 1024, 8192):
            tags = application.unique(seed, n)
            assert type(tags) is tuple and len(tags) == len(set(tags)) == n
            assert tags == application.unique(seed, n)
            for tag in tags:
                assert type(tag) is str and 1 <= len(tag) <= 96
                assert tag.isascii() and tag.isprintable()
                match = pattern.fullmatch(tag)
                assert match and 1 <= int(match[2]) <= 64
                assert 1 <= int(match[4]) <= 131072
                district = application.convert(tag)
                assert type(district) is str and district == match[1]
            _compare(tags)
            _compare(tags[::-1])
            _compare(tags[1::2] + tags[::2])
            if n == 8192:
                large.append(tags)
    a, b = large
    assert a != b
    _compare(a[721:722] * 8192)
    _compare((a[5], b[12], b[12], a[5], a[3]) * 37)
    _compare(b[::2] + a[::-2])


if __name__ == "__main__":
    main()
