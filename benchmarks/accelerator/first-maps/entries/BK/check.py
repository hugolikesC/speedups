"""Check the fixture format, independent score totals and complete batch order."""

import application


def expected(card):
    club, *fields = card.split(b' ')
    assert len(club) == 8 and len(fields) == 22
    scored = conceded = games = wins = draws = 0
    for field in fields:
        if field == b'-:-':
            continue
        assert len(field) == 3 and field[1] == 58
        a, b = map(int, field.split(b':'))
        assert 0 <= a <= 9 and 0 <= b <= 9
        scored += a
        conceded += b
        games += 1
        wins += a > b
        draws += a == b
    losses = games - wins - draws
    return (f'{club.decode("ascii")} {games} {wins} {draws} {losses} '
            f'{scored} {conceded} {scored - conceded:+d} {3 * wins + draws}').encode('ascii')


def compare(items, hand=None):
    direct = tuple(map(application.convert, items))
    if hand is not None:
        assert direct == hand
    batch = application.fast(items)
    assert type(batch) is tuple and batch == direct
    assert all(type(row) is bytes and len(row) <= 128 for row in direct + batch)
    return batch


def generated(seed, n):
    cards = application.unique(seed, n)
    assert type(cards) is tuple and len(cards) == len(set(cards)) == n
    assert cards == application.unique(seed, n)
    assert len({card[:8] for card in cards}) == n
    for card in cards:
        assert type(card) is bytes and 1 <= len(card) <= 96
        assert all(32 <= byte <= 126 for byte in card)
    results = compare(cards)
    assert results == tuple(map(expected, cards))
    return cards


def main():
    label = application.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert label.isascii() and label.isprintable() and '|' not in label
    cards = (
        b'L008-C07 3:1 1:1 0:2 2:0' + b' -:-' * 18,
        b'L123-C04' + b' 0:9' * 22,
        b'L002-C09' + b' 9:0' * 22,
        b'L008-C07' + b' -:-' * 22,
        b'L999-C12' + b' 9:9' * 21 + b' 0:1',
        b'L000-C01' + b' 9:0 0:9' * 11,
    )
    rows = (
        b'L008-C07 4 2 1 1 6 4 +2 7',
        b'L123-C04 22 0 0 22 0 198 -198 0',
        b'L002-C09 22 22 0 0 198 0 +198 66',
        b'L008-C07 0 0 0 0 0 0 +0 0',
        b'L999-C12 22 0 21 1 189 190 -1 21',
        b'L000-C01 22 11 0 11 99 99 +0 33',
    )
    compare((), ())
    saved = compare(cards, rows)
    compare(cards[::-1] + cards + cards, rows[::-1] + rows + rows)
    for n in (0, 1, 11, 12, 13, 129, 8192):
        left = generated(1, n)
        right = generated(2, n)
        if n:
            assert left != right
        compare(left[::2] + left[1::2][::-1])
        mixed = right[::7] + left[::-5] + right[:1] * 13
        compare(mixed + mixed[::-1] + cards)
    assert saved == rows
    print('Hand rows, seeded cards, independent totals and batch order passed.')


if __name__ == '__main__':
    main()
