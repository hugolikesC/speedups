"""Check the record format, round-robin schedule and points awarded."""

import application


def check_batch(records):
    points = {"H": 3, "D": 1, "A": 0}
    expected = tuple(points[row.split()[-1]] for row in records)
    single = tuple(map(application.convert, records))
    batch = application.fast(records)
    assert type(batch) is tuple
    assert all(type(x) is int for x in single)
    assert all(type(x) is int for x in batch)
    assert batch == single == expected
    return batch


def schedule(seed):
    records = application.unique(seed, 8192)
    assert type(records) is tuple and len(records) == len(set(records)) == 8192
    assert records == application.unique(seed, 8192)
    seen = set()
    fixtures = set()
    for row in records:
        assert type(row) is str and row.isascii() and row.isprintable()
        assert len(row) == 23
        event, week, pair, result = row.split(" ")
        home, away = pair.split("-")
        assert event == f"{seed:010d}" and result in {"H", "D", "A"}
        assert len(week) == 2 and week.isdigit() and 1 <= int(week) <= 30
        assert home != away
        for club in (home, away):
            assert len(club) == 3 and club.isdigit() and 1 <= int(club) <= 560
            assert (week, club) not in seen
            seen.add((week, club))
        assert (int(home) - 1) // 16 == (int(away) - 1) // 16
        assert (home, away) not in fixtures
        if int(week) > 15:
            assert (away, home) in fixtures
        fixtures.add((home, away))
    for n in (0, 1, 7, 8, 9, 17, 239, 240, 241, 8192):
        shorter = application.unique(seed, n)
        assert type(shorter) is tuple and shorter == records[:n]
        check_batch(shorter)
    return records


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    examples = ("0000000001 01 016-001 H",
                "0000000001 01 015-002 A",
                "0000000002 01 003-014 D")
    assert check_batch(()) == ()
    assert check_batch(examples) == (3, 0, 1)
    assert check_batch(examples * 4) == (3, 0, 1) * 4
    first = schedule(1)
    second = schedule(2)
    assert first != second
    check_batch(first[::-1])
    check_batch(second[1::2] + second[::2])
    check_batch((first[-1],) * 8192)
    mixed = first[::4] + second[::-4] + examples + first[::4]
    held = check_batch(mixed)
    assert check_batch(mixed[::-1]) == held[::-1]
    print("Passed result cards, two full schedules, short batches and mixed orders")


if __name__ == "__main__":
    main()
