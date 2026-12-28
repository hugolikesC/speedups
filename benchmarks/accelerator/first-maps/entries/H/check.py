"""Deterministic checks for generated fixtures and board lines."""

import application


def _reference(ticket):
    kickoff, rule, fixture = ticket.split(" ", 2)
    hours, minutes = map(int, kickoff.split(":"))
    periods, rest = rule.split("x")
    length, rest = rest.split("+")
    gap, reset = map(int, rest.split("/"))
    start = hours * 60 + minutes
    end = start + int(periods) * (int(length) + gap) - gap
    ready = end + reset
    ready += (-ready) % 15
    return "%s-%02d:%02d next %02d:%02d %s" % (
        kickoff, end // 60, end % 60, ready // 60, ready % 60, fixture)


def _compare(items):
    expected = tuple(map(_reference, items))
    assert tuple(map(application.convert, items)) == expected
    actual = application.fast(items)
    assert type(actual) is tuple and actual == expected
    assert all(type(row) is str and len(row) <= 128 for row in actual)


def _hand():
    # Four eight-minute periods and three two-minute breaks end at 09:38.
    # Seven minutes leave an exact slot. One extra minute defers to 10:00.
    cases = (
        ("09:00 4x08+02/07 R01 D04 C1 05 v 12", "09:00-09:38 next 09:45 R01 D04 C1 05 v 12"),
        ("09:00 4x08+02/08 R01 D04 C2 03 v 10", "09:00-09:38 next 10:00 R01 D04 C2 03 v 10"),
        ("09:00 4x08+02/07 R03 D02 C1 02 v 17", "09:00-09:38 next 09:45 R03 D02 C1 02 v 17"),
        ("13:52 1x28+10/00 R02 D05 C3 07 v 22", "13:52-14:20 next 14:30 R02 D05 C3 07 v 22"),
        ("23:50 2x20+05/08 R07 D01 C4 13 v 18", "23:50-24:35 next 24:45 R07 D01 C4 13 v 18"),
    )
    for ticket, line in cases:
        value = application.convert(ticket)
        assert type(value) is str and value == line == _reference(ticket)
    tickets, lines = zip(*cases)
    assert application.fast(tickets) == lines
    _compare(tickets[::-1] + tickets + tickets[:2])


def _season(seed):
    tickets = application.unique(seed, 8192)
    assert type(tickets) is tuple and len(set(tickets)) == len(tickets) == 8192
    assert application.unique(seed, 8192) == tickets
    assert len({row[:16] for row in tickets}) <= 35 * 6
    opponents, played, courts = set(), set(), {}
    for ticket in tickets:
        assert type(ticket) is str and 1 <= len(ticket) <= 96
        assert ticket.isascii() and ticket.isprintable()
        start, rule, week, division, court, a, versus, b = ticket.split()
        assert len(start) == 5 and len(rule) == 10 and versus == "v" and a != b
        assert 1 <= int(a) <= 28 and 1 <= int(b) <= 28
        pair = division, min(a, b), max(a, b)
        assert pair not in opponents
        opponents.add(pair)
        for side in (a, b):
            appearance = week, division, side
            assert appearance not in played
            played.add(appearance)
        key = week, division, court
        assert start >= courts.get(key, "00:00")
        courts[key] = _reference(ticket).split()[2]
        assert type(application.convert(ticket)) is str
    for n in (0, 1, 2, 4, 14, 15, 43, 335, 336, 337, 1025):
        short = application.unique(seed, n)
        assert type(short) is tuple and short == tickets[:n]
        _compare(short)
    _compare(tickets)
    return tickets


def main():
    label = application.label()
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 1 <= len(label) <= 60 and "|" not in label
    _hand()
    first, second = _season(1), _season(2)
    assert first != second
    _compare(first[::2] + first[1::2])
    _compare((first[0],) * 99)
    mixed = first[1:301:3] + second[500:100:-4]
    copies = tuple((" " + row)[1:] for row in mixed)
    _compare(mixed + copies[::-1] + mixed[::2])


if __name__ == "__main__":
    main()
