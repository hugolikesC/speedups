"""Check labels against an independent numbering of stops along the walk."""

import re

import application


def expected(tag):
    aisle, bay, face, level, carton = re.fullmatch(
        r"(0[1-9]|[1-3][0-9]|4[0-8])-([0-9]{2})([LR])-([1-6]):BX([0-9]{13})",
        tag,
    ).groups()
    position = 2 * int(bay) + "LR".index(face)
    if int(aisle) % 2 == 0:
        position = 199 - position
    step, side = divmod(position, 2)
    return f"{aisle}{step:02d}{'LR'[side]}{level}:BX{carton}"


def check_batch(items):
    assert type(items) is tuple
    assert all(type(s) is str and s.isascii() and s.isprintable()
               and 1 <= len(s) <= 96 for s in items)
    correct = tuple(map(expected, items))
    for answers in (tuple(map(application.convert, items)), application.fast(items)):
        assert type(answers) is tuple and answers == correct
        assert all(type(s) is str and len(s) <= 128 for s in answers)


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title

    examples = (
        ("07-42L-3:BX0000000000123", "0742L3:BX0000000000123"),
        ("08-42L-3:BX0000000000123", "0857R3:BX0000000000123"),
        ("02-00R-6:BX9999999999999", "0299L6:BX9999999999999"),
        ("48-99L-1:BX0000000000001", "4800R1:BX0000000000001"),
    )
    tags, keys = zip(*examples)
    assert tuple(map(application.convert, tags)) == keys
    assert application.fast(tags * 4) == keys * 4
    check_batch(())
    check_batch(tags)
    check_batch(tuple(f"{aisle}-{bay:02d}{face}-2:BX0000000000001"
                      for aisle in ("01", "02") for bay in range(100) for face in "LR"))

    jobs = []
    for seed in (1, 2):
        for n in (0, 1, 7, 8, 33, 49, 256, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            check_batch(items)
        jobs.append(items)
    first, second = jobs
    assert set(first).isdisjoint(second)
    check_batch(first[::-1])
    check_batch(second[1::2] + second[::2])
    check_batch(first[:3] * 400 + second[76:80] * 400)
    check_batch((first[-1],) * 8192)
    check_batch(first[::5] + second[7::3] + first[::-5])
    check_batch(tags * 5 + second[:100] + first[-7:] + tags)


if __name__ == "__main__":
    main()
