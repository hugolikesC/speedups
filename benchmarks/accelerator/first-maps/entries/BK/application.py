"""Produce football standings rows from fixed-width club score cards."""

_SLOTS = 22
_ROW = b'%s %d %d %d %d %d %d %+d %d'


def label():
    return 'Football standings from fixture cards'


def unique(seed, n):
    """Make both club reports of each fixture agree within a division."""
    cards = []
    for block in range((n + 11) // 12):
        division = (seed + block) % 1000
        rows = [[b'L%03d-C%02d' % (division, team + 1)] for team in range(12)]
        for home in range(12):
            for away in range(12):
                if home == away:
                    continue
                fixture = (division * 12 + home) * 12 + away
                # An integer schedule keeps generation independent of library
                # versions. The minimum of three digits favors small scores.
                value = (seed + 7919 * fixture) ** 2 % 10000019
                if value < 2000000:
                    rows[home].append(b' -:-')
                    rows[away].append(b' -:-')
                else:
                    a, b = divmod(value % 1000000, 1000)
                    h = min(a % 10, a // 10 % 10, a // 100)
                    v = min(b % 10, b // 10 % 10, b // 100)
                    rows[home].append(b' %d:%d' % (h, v))
                    rows[away].append(b' %d:%d' % (v, h))
        cards.extend(b''.join(row) for row in rows[:n - len(cards)])
    return tuple(cards)


def convert(item):
    """Return club, games played, wins, draws, losses, GF, GA, GD and points."""
    club, *scores = item.split()
    wins = draws = losses = goals = against = 0
    for token in scores:
        if token == b'-:-':
            continue
        own = token[0] - 48
        other = token[2] - 48
        goals += own
        against += other
        if own > other:
            wins += 1
        elif own < other:
            losses += 1
        else:
            draws += 1
    return _ROW % (club, wins + draws + losses, wins, draws, losses, goals,
                   against, goals - against, 3 * wins + draws)


def fast(items):
    if not items:
        return ()
    pack = int.from_bytes
    bias = pack(b'\x7f' * _SLOTS, 'little')
    high = pack(b'\x80' * _SLOTS, 'little')
    rows = dict.fromkeys(items)
    for card in rows:
        first = card[9::4]
        played = _SLOTS - first.count(b'-')
        left = pack(first, 'little')
        right = pack(card[11::4], 'little')

        # Each biased difference fits one byte. Its high bit marks a win.
        delta = left - right
        wins = ((bias + delta) & high).bit_count()
        losses = ((bias - delta) & high).bit_count()
        draws = played - wins - losses

        # Each base-256 place contributes one modulo 255. Subtract the
        # ASCII cost of the zero digits and the unplayed markers.
        base = 45 * _SLOTS + 3 * played
        goals = (left - base) % 255
        against = (right - base) % 255
        rows[card] = _ROW % (card[:8], played, wins, draws, losses, goals,
                             against, goals - against, 3 * wins + draws)
    if len(rows) == len(items):
        return tuple(rows.values())
    return tuple(map(rows.__getitem__, items))
