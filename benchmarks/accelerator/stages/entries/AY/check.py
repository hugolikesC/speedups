"""Check work order labels against hand examples and a Thursday-based oracle."""

from datetime import date

import application


def by_thursday(text):
    day = date.fromisoformat(text)
    thursday = date.fromordinal(day.toordinal() + 3 - day.weekday())
    year = thursday.year
    week = 1 + (thursday - date(year, 1, 1)).days // 7
    return f"{year:04d}-W{week:02d}"


def compare(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and len(result) == len(items)
    assert result == direct
    for got, want in zip(result, direct):
        assert type(got) is type(want) is str
        assert got.isascii() and got.isprintable() and 1 <= len(got) <= 120
    return result


def hand_checks():
    examples = (
        (b"2021-01-01|WO-00000000004237", "2021-01-01", "2020-W53"),
        (b"2021-01-04|WO-00000000004238", "2021-01-04", "2021-W01"),
        (b"2020-12-31|WO-00000000004239", "2020-12-31", "2020-W53"),
        (b"2021-01-03|WO-00000000004240", "2021-01-03", "2020-W53"),
        (b"2018-12-31|WO-00000000004241", "2018-12-31", "2019-W01"),
        (b"2024-02-29|WO-00000000004242", "2024-02-29", "2024-W09"),
        (b"2021-01-01|WO-00000000004243", "2021-01-01", "2020-W53"),
        (b"2100-03-01|WO-00000000004244", "2100-03-01", "2100-W09"),
    )
    for item, stamp, expected in examples:
        assert application.prepare(item) == stamp
        assert application.finish(stamp) == by_thursday(stamp) == expected
    assert compare(tuple(row[0] for row in examples)) == tuple(row[2] for row in examples)
    assert compare(()) == ()


def generated(seed):
    sizes = ((8192, 8192), (8192, 127), (8192, 8191), (129, 17),
             (32, 1), (17, 9), (9, 8), (3, 2), (1, 1), (0, 0))
    canonical = {}
    for n, k in sizes:
        rows = application.make(seed, n, k)
        assert type(rows) is tuple and len(rows) == n
        assert rows == application.make(seed, n, k)
        assert len(set(rows)) == n
        values = tuple(map(application.prepare, rows))
        assert len(set(values)) == k
        answers = compare(rows)
        tickets = set()
        for i, (row, value, answer) in enumerate(zip(rows, values, answers)):
            assert type(row) is bytes and 1 <= len(row) <= 120
            assert all(32 <= char <= 126 for char in row)
            raw_date, ticket = row.split(b"|")
            assert ticket.startswith(b"WO-") and ticket[3:].isdigit()
            tickets.add(ticket)
            assert type(value) is str and value.isascii() and value.isprintable()
            assert len(value) == 10 and value == raw_date.decode("ascii")
            assert canonical.setdefault(i % k, value) == value
            assert by_thursday(value) == answer
        assert len(tickets) == n
        if n == k == 8192:
            compare(rows[::2] + rows[1::2][::-1])
        if n == 8192 and k == 127:
            mixed = rows
    assert len(canonical) == 8192
    return mixed


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    hand_checks()
    left, right = generated(1), generated(2)
    assert left != right
    compare(left[::-1])
    compare(left[1::2] + left[::2][::-1])
    compare((right[17],) * 65)
    compare(tuple(x for pair in zip(right[:512], left[::16]) for x in pair))
    compare((left[5], right[7], left[5], left[0], right[7], right[0]))


if __name__ == "__main__":
    main()
