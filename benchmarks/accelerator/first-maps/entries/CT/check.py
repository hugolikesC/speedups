"""Verify shelf keys independently using decimal place values."""

import application


def numerals():
    tens = ("", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC")
    ones = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX")
    return {"C" * (v // 100) + tens[v // 10 % 10] + ones[v % 10]: v
            for v in range(1, 129)}


def expected(item, roman):
    title, volume, number = item.split(" / ")
    words = title.replace("-", " ").split()
    if words[0] == "The":
        words = words[1:]
    name = "_".join("and" if word == "&" else word.lower() for word in words)
    issue = int(number)
    assert 1 <= issue <= 12 and str(issue) == number
    return "%s/%03d/%02d" % (name, roman[volume], issue)


def compare(items, answers):
    standard = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple
    for values in (standard, actual):
        assert values == answers
        assert all(type(value) is str and len(value) <= 128 for value in values)


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand = (
        ("The North-West Review / I / 1", "north_west_review/001/01"),
        ("Rail & River Gazette / IV / 12", "rail_and_river_gazette/004/12"),
        ("The Glass Harbor Record / IX / 10", "glass_harbor_record/009/10"),
        ("Hill & Hollow Observer / XLIV / 7", "hill_and_hollow_observer/044/07"),
        ("The East Bank Bulletin / LXXXIX / 2", "east_bank_bulletin/089/02"),
        ("The Copper Coast Journal / XCIX / 9", "copper_coast_journal/099/09"),
        ("Stone & Slate Monthly / C / 3", "stone_and_slate_monthly/100/03"),
        ("The Pine Ridge Chronicle / CXXVIII / 8", "pine_ridge_chronicle/128/08"),
    )
    compare(*zip(*hand))
    roman = numerals()
    assert len(roman) == 128
    issues = tuple("The East Bank Record / %s / %d" % (v, i)
                   for v in roman for i in range(1, 13))
    answers = tuple(expected(item, roman) for item in issues)
    compare(issues, answers)
    assert answers == tuple(sorted(answers))

    samples = []
    for seed in (1, 2):
        for n in (0, 1, 7, 8, 23, 257, 8192):
            items = application.unique(seed, n)
            assert type(items) is tuple and len(items) == len(set(items)) == n
            assert items == application.unique(seed, n)
            assert all(type(s) is str and s.isascii() and s.isprintable()
                       and 1 <= len(s) <= 96 for s in items)
            compare(items, tuple(expected(item, roman) for item in items))
        samples.append(items)

    a, b = samples
    assert a != b
    mixed = tuple(part for pair in zip(a[:1800], b[-1800:]) for part in pair)
    for items in ((), a[::-1], b[1::2] + b[::2], (a[17],) * 100,
                  mixed, mixed[::5] + mixed[::-1] + mixed[::5]):
        compare(items, tuple(expected(item, roman) for item in items))
    print("Passed hand examples, all 1536 volume/issue pairs, both seeds through 8192,"
          " and mixed, repeated and reordered inputs.")


if __name__ == "__main__":
    main()
