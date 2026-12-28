"""Verify the departure feed and the complete ordered bay column."""

import application


def _generate(seed, n):
    rows = application.unique(seed, n)
    assert type(rows) is tuple and len(rows) == n and len(set(rows)) == n
    assert rows == application.unique(seed, n)
    slots = set()
    for row in rows:
        assert type(row) is str and 1 <= len(row) <= 96
        assert row.isascii() and row.isprintable()
        time, stop, route, bay = row.split(" ")
        assert len(time) == 5 and time[2] == ":"
        hour, minute = (int(part) for part in time.split(":"))
        assert 5 <= hour < 21 and 0 <= minute < 60
        assert len(stop) == 6 and stop[0] == "S" and stop[1:].isdigit()
        assert 1 <= int(route) <= 1000
        assert len(bay) == 1 and bay in "ABCDEFGH"
        slots.add((stop, bay, hour, minute // 15))
    assert len(slots) == n
    return rows


def _check(rows, expected=None):
    if expected is None:
        expected = tuple(row.split(" ")[3] for row in rows)
    direct = tuple(map(application.convert, rows))
    full = application.fast(rows)
    assert type(full) is tuple
    assert all(type(value) is str and len(value) == 1 for value in direct)
    assert all(type(value) is str and len(value) == 1 for value in full)
    assert expected == direct == full
    return full


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and "|" not in label
    _check((), ())
    _check(("05:00 S00001 1 A", "20:59 S00088 1000 H", "11:31 S00328 28 C"),
           ("A", "H", "C"))
    assert application.unique(1, 1) == ("05:00 S00001 1 A",)
    assert application.unique(2, 1) == ("05:01 S00001 1 B",)

    for n in (0, 1, 7, 128, 129, 8192):
        a = _generate(1, n)
        b = _generate(2, n)
        assert not n or a != b
        prior = _check(a)
        _check(b)
        _check(a[::-1])
        _check(b[1::2] + b[::2])
        _check(a[:9] * 3 + b[-11:] + a[2:5] + b[:12] * 2)
        assert prior == tuple(row.split(" ")[3] for row in a)
    print("PASS hand cases and both seeds through 8192 distinct departures")


if __name__ == "__main__":
    main()
