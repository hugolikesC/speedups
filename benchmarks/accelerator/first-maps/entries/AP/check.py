"""Independent field parsing and exact first-batch checks."""

import application as app


def by_field(row):
    divider = b"|" if b"|" in row else b"/"
    service, route, times = (part.strip() for part in row.split(divider))
    operator, number = service[:2], service[-4:]
    assert operator.isalpha() and number.isdigit()
    start, finish = (s.strip(b" -=") for s in route.split(b">"))
    assert start.isalpha() and finish.isalpha() and len(start) == len(finish) == 3
    assert start != finish
    suffix = b"+1" if times.endswith(b"+1") else b""
    dep, arr = (s.strip(b" -=") for s in times.removesuffix(suffix).split(b">"))
    for clock in (dep, arr):
        assert 0 <= int(clock[:2]) < 24 and 0 <= int(clock[-2:]) < 60
    return (operator.upper() + number + b"/" + start.upper() + b">" + finish.upper()
            + b"/" + dep[:2] + dep[-2:] + b">" + arr[:2] + arr[-2:] + suffix)


def compare(rows):
    expected = tuple(map(app.convert, rows))
    assert all(type(value) is bytes and len(value) <= 128 for value in expected)
    actual = app.fast(rows)
    assert type(actual) is tuple and actual == expected
    assert all(type(value) is bytes and len(value) <= 128 for value in actual)
    return actual


def main():
    title = app.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert title.isascii() and title.isprintable() and "|" not in title
    hand = (
        (b"ar-0148 | oak -> bay | 21:40 -> 00:15+1", b"AR0148/OAK>BAY/2140>0015+1"),
        (b"EV 0612 / ALD>GLN / 09.10>10.35", b"EV0612/ALD>GLN/0910>1035"),
        (b"wr0032|bay => ced|0615 => 0705", b"WR0032/BAY>CED/0615>0705"),
        (b"GL.0317 / ALD->ELM / 10:35 > 12:55", b"GL0317/ALD>ELM/1035>1255"),
    )
    for row, key in hand:
        assert by_field(row) == app.convert(row) == key
    cards = tuple(row for row, _ in hand)
    assert compare(cards * 5) == tuple(key for _, key in hand) * 5
    assert compare(()) == ()
    compare((cards[0],) * 96)

    large = []
    for seed in (1, 2):
        for n in (0, 1, 7, 8, 31, 64, 65, 247, 8192):
            rows = app.unique(seed, n)
            assert type(rows) is tuple and len(rows) == len(set(rows)) == n
            assert rows == app.unique(seed, n)
            assert all(type(row) is bytes and 1 <= len(row) <= 96
                       and all(32 <= c <= 126 for c in row) for row in rows)
            keys = compare(rows)
            assert keys == tuple(map(by_field, rows))
            assert len(set(keys)) == n
            if n == 8192:
                assert any(key.endswith(b"+1") for key in keys)
                assert compare(rows[::-1]) == keys[::-1]
                large.append(rows)

    first, second = large
    assert first != second
    mixed = first[3:60:3] + second[4:75:4]
    compare(mixed[1::2] + mixed[::2])
    compare(mixed[:8] * 12 + mixed[::-1] + mixed[:4] * 10)
    compare(first[:32] + second[:3] * 64 + first[-32:])
    compare(cards + mixed + cards[::-1])


if __name__ == "__main__":
    main()
