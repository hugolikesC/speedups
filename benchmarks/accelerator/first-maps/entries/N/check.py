"""Check clocks, station spelling and the order of every returned row."""

import application


def _compare(items, expected=None):
    direct = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == direct
    if expected is not None:
        assert actual == expected
    for output in (actual, direct):
        assert all(type(x) is str and x.isascii() and x.isprintable()
                   and len(x) <= 128 for x in output)


def _expected(row, accents):
    # Independent check using the generated alphabet and minutes since midnight.
    clock, line, to, via, bay = row.split("|")
    assert len(clock) == 5 and clock[2] == ":"
    assert len(line) == 3 and 1 <= int(line) <= 999
    assert len(bay) == 2 and 1 <= int(bay) <= 99
    assert to != via and 1 <= len(to) <= 24 and 1 <= len(via) <= 24
    h, m = int(clock[:2]), int(clock[3:])
    assert 0 <= h < 48 and 0 <= m < 60
    day, minute = divmod(60 * h + m, 1440)
    local = "%02d:%02d" % divmod(minute, 60)
    if day:
        local += "+1"
    stops = (to + " VIA " + via).upper().translate(accents)
    return " ".join((local, "R" + line.lstrip("0"), "TO", stops, "/ BAY", bay.lstrip("0")))


def check():
    label = application.label()
    assert type(label) is str and label.isprintable() and label.isascii()
    assert 1 <= len(label) <= 60 and "|" not in label

    hand = (
        ("23:59|007|Marché|Gare Sud|03", "23:59 R7 TO MARCHE VIA GARE SUD / BAY 3"),
        ("24:00|007|Marché|Gare Sud|03", "00:00+1 R7 TO MARCHE VIA GARE SUD / BAY 3"),
        ("25:09|042|Île Verte|Hôtel de Ville|12", "01:09+1 R42 TO ILE VERTE VIA HOTEL DE VILLE / BAY 12"),
        ("47:59|999|Forêt|Théâtre|01", "23:59+1 R999 TO FORET VIA THEATRE / BAY 1"),
        ("00:00|007|Marché|Gare Sud|04", "00:00 R7 TO MARCHE VIA GARE SUD / BAY 4"),
    )
    rows, expected = zip(*hand)
    _compare((), ())
    _compare(rows, expected)
    _compare(rows[::-1] + rows[:2], expected[::-1] + expected[:2])
    _compare((rows[1],) * 41, (expected[1],) * 41)

    accents = str.maketrans("ÉÈÊÂÎÔ", "EEEAIO")
    samples = []
    for seed in (1, 2):
        full = application.unique(seed, 8192)
        assert full == application.unique(seed, 8192)
        assert type(full) is tuple and len(full) == len(set(full)) == 8192
        assert all(type(item) is str and item.isprintable() and 1 <= len(item) <= 96
                   for item in full)
        oracle = tuple(_expected(row, accents) for row in full)
        _compare(full, oracle)
        for n in (0, 1, 2, 3, 31, 64, 65, 257):
            items = application.unique(seed, n)
            assert type(items) is tuple and items == full[:n]
            _compare(items[::2] + items[1::2])
        samples.append(full[::29])
    a, b = samples
    assert a != b
    _compare(a[::-1] + b + a + b[1::3])


if __name__ == "__main__":
    check()
