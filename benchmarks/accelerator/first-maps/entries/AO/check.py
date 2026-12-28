"""Check board lines, schedule construction and arbitrary batch ordering."""

from datetime import date
import re

import application


def _independent(item):
    stamp, offset, league, home, away, court = item.split("|")
    day = date.fromisoformat(stamp[:10])
    minutes = 60 * int(stamp[11:13]) + int(stamp[14:16]) + int(offset)
    days, clock = divmod(minutes, 1440)
    local = date.fromordinal(day.toordinal() + days)
    weekday = "Mon Tue Wed Thu Fri Sat Sun".split()[local.isoweekday() - 1]
    hour, minute = divmod(clock, 60)
    return "%s %s %02d:%02d | %s %s | %s v %s" % (
        weekday, local, hour, minute, league, court, home, away
    )


def _compare(items, expected=None):
    standard = tuple(map(application.convert, items))
    actual = application.fast(items)
    assert type(actual) is tuple and actual == standard
    if expected is not None:
        assert actual == expected
    for batch in (actual, standard):
        assert all(type(line) is str and 0 < len(line) <= 128 for line in batch)


def _hand():
    games = (
        "2024-02-29T20:45Z|+330|L041|T05|T12|C03",
        "2024-02-29T20:45Z|-300|L072|T01|T02|C01",
        "2024-01-01T03:30Z|-480|L007|T16|T01|C01",
        "2024-12-31T23:30Z|+060|L020|T09|T10|C06",
        "2024-02-29T20:45Z|+330|L041|T07|T08|C05",
    )
    wanted = (
        "Fri 2024-03-01 02:15 | L041 C03 | T05 v T12",
        "Thu 2024-02-29 15:45 | L072 C01 | T01 v T02",
        "Sun 2023-12-31 19:30 | L007 C01 | T16 v T01",
        "Wed 2025-01-01 00:30 | L020 C06 | T09 v T10",
        "Fri 2024-03-01 02:15 | L041 C05 | T07 v T08",
    )
    _compare((), ())
    _compare(games, wanted)
    _compare(games[::-1] + games, wanted[::-1] + wanted)
    _compare(games[:1] * 127, wanted[:1] * 127)


def main():
    title = application.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    _hand()
    record = re.compile(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z\|[+-][0-9]{3}"
        r"\|L[0-9]{3}\|T[0-9]{2}\|T[0-9]{2}\|C[0-9]{2}"
    )
    samples = []
    for seed in (1, 2):
        for n in (0, 1, 7, 31, 1031, 8192):
            rows = application.unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == application.unique(seed, n)
            assert all(type(row) is str and 1 <= len(row) <= 96
                       and record.fullmatch(row) for row in rows)
            _compare(rows, tuple(map(_independent, rows)))
        for i in range(0, 8192, 8):
            teams = [t for row in rows[i:i + 8] for t in row.split("|")[3:5]]
            assert sorted(teams) == [f"T{j:02d}" for j in range(1, 17)]
        _compare(rows[1::2] + rows[::2])
        samples.append(rows[::73])
    left, right = samples
    assert left != right
    mixed = tuple(x for pair in zip(left, right[::-1]) for x in pair)
    _compare(mixed + left + mixed[::-1] + right)


if __name__ == "__main__":
    main()
