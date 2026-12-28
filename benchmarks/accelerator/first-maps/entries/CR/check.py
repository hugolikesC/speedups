"""Independent checks of the fixture schedule, scoring rules and batch replay."""

from application import convert, fast, label, unique


def expected(item):
    league, round_id, clubs, side, score, stage = item.decode('ascii').split()
    home, away = map(int, score.split('-'))
    assert side in ('H', 'A') and stage in ('RT', 'OT', 'SO')
    assert 0 <= home <= 7 and 0 <= away <= 7 and home != away
    assert stage == 'RT' or abs(home - away) == 1
    winner = 'H' if home > away else 'A'
    points = 3 if stage == 'RT' else 2
    if side != winner:
        points = 3 - points
    goals = home if side == 'H' else away
    cost = home + away - goals
    marker = 'W' if points >= 2 else 'L'
    return f'{marker} {goals}-{cost} {stage}  GD {goals-cost:+d}  PTS {points}'.encode('ascii')


def schedule(rows):
    fixtures = set()
    for i in range(0, len(rows), 2):
        league, day, clubs, side, score, stage = rows[i].split()
        assert side == b'H'
        assert rows[i + 1].split() == [league, day, clubs, b'A', score, stage]
        assert (league, day, clubs) not in fixtures
        fixtures.add((league, day, clubs))
    # The first complete league has 30 rounds and every directed pairing once.
    clubs = {b'C%02d' % i for i in range(1, 17)}
    pairings = set()
    for day in range(30):
        games = rows[16 * day:16 * (day + 1):2]
        pairs = [game.split()[2].split(b'-') for game in games]
        assert {club for pair in pairs for club in pair} == clubs
        pairings.update(tuple(pair) for pair in pairs)
    assert pairings == {(a, b) for a in clubs for b in clubs if a != b}


def batch(items):
    wanted = tuple(map(convert, items))
    got = fast(items)
    assert type(got) is tuple and got == wanted
    assert all(type(x) is bytes and len(x) <= 128 for x in got)
    assert all(type(y) is bytes and y == expected(x) for x, y in zip(items, wanted))


def check():
    name = label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and '|' not in name
    examples = (
        (b'L01 R01 C02-C16 H 4-2 RT', b'W 4-2 RT  GD +2  PTS 3'),
        (b'L01 R01 C02-C16 A 4-2 RT', b'L 2-4 RT  GD -2  PTS 0'),
        (b'L07 R02 C02-C08 A 3-4 OT', b'W 4-3 OT  GD +1  PTS 2'),
        (b'L07 R02 C02-C08 H 3-4 OT', b'L 3-4 OT  GD -1  PTS 1'),
        (b'L02 R11 C14-C07 A 1-0 SO', b'L 0-1 SO  GD -1  PTS 1'),
        (b'L02 R11 C14-C07 H 1-0 SO', b'W 1-0 SO  GD +1  PTS 2'),
    )
    for item, cell in examples:
        assert convert(item) == cell
        assert fast((item,)) == (cell,)
    batch(())
    batches = []
    for seed in (1, 2):
        rows = unique(seed, 8192)
        schedule(rows)
        for n in (0, 1, 2, 31, 127, 128, 481, 8192):
            sample = unique(seed, n)
            assert type(sample) is tuple and len(sample) == len(set(sample)) == n
            assert sample == rows[:n] == unique(seed, n)
            assert all(type(x) is bytes and 1 <= len(x) <= 96 and
                       all(32 <= c <= 126 for c in x) for x in sample)
            batch(sample)
        batches.append(rows)
    a, b = batches
    assert a != b
    assert a[0] == examples[0][0]
    batch(a[1::2] + a[::2])
    batch(b[::-1])
    batch(a[:93] + b[21:103] + a[17:80])
    batch((b[0],) * 257)
    batch((a[:7] + b[:4]) * 50)
    batch((a[9],) * 32 + b[:300] + (a[9], a[88]))
    batch(b[:33] + (a[2],) * 200)


if __name__ == '__main__':
    check()
    print('Fixture, scoring and replay checks passed.')
