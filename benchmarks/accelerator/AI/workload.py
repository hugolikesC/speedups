"""A soccer league's rotating results ribbon and match comparison panels."""

from random import Random


_SLOTS = "ABCDEFGHIJKLMNOP"
_FIELDS = ("hw", "hd", "hl", "aw", "ad", "al", "side", "gf", "ga")


def label():
    return "Live soccer form across scoreboard panels"


def score(item, read):
    """Return a rate in whole basis points, or -1 for an empty record."""
    team, column = divmod(item, 15)
    split, metric = divmod(column, 5)
    prefix = _SLOTS[team] + "_"
    w = d = loss = 0
    if split != 2:
        w = read(prefix + "hw")
        d = read(prefix + "hd")
        loss = read(prefix + "hl")
    if split != 1:
        w += read(prefix + "aw")
        d += read(prefix + "ad")
        loss += read(prefix + "al")
    side = read(prefix + "side")
    if side and (split == 0 or split == side):
        gf = read(prefix + "gf")
        ga = read(prefix + "ga")
        if gf > ga:
            w += 1
        elif gf < ga:
            loss += 1
        else:
            d += 1
    games = w + d + loss
    if not games:
        return -1
    if metric == 4:
        return 10000 * (3 * w + d) // (3 * games)
    return 10000 * (w, d, loss, w + d)[metric] // games


def post(value):
    """Display a whole percent with ties rounded up, or 255 for a dash."""
    return 255 if value < 0 else (value + 50) // 100


def _rates(w, d, loss):
    games = w + d + loss
    if not games:
        return b"\xff" * 5
    half = games // 2
    possible = 3 * games
    return bytes(((100 * w + half) // games,
                  (100 * d + half) // games,
                  (100 * loss + half) // games,
                  (100 * (w + d) + half) // games,
                  (100 * (3 * w + d) + possible // 2) // possible))


def special(payload):
    """Project changed club records, then gather the requested display bytes."""
    initial, frames = payload
    rows = {}
    address = {}
    for field, value in initial:
        slot = ord(field[0]) - ord("A")
        index = _FIELDS.index(field[2:])
        if slot not in rows:
            rows[slot] = [0] * 9
        rows[slot][index] = value
        address[field] = slot, index

    dirty = rows.copy()
    last = [None] * 240
    rates = {}
    board = bytearray(256)
    replies = {}
    output = []
    for changes, items in frames:
        for field, value in changes:
            slot, index = address[field]
            row = rows[slot]
            if row[index] != value:
                row[index] = value
                dirty[slot] = row

        for slot, row in dirty.items():
            completed = row[:6]
            side = row[6]
            if side:
                outcome = 0 if row[7] > row[8] else 2 if row[7] < row[8] else 1
                completed[3 * (side - 1) + outcome] += 1
            a, b, c, x, y, z = completed
            base = 15 * slot
            for offset, record in ((base, (a + x, b + y, c + z)),
                                   (base + 5, (a, b, c)),
                                   (base + 10, (x, y, z))):
                if last[offset] != record:
                    last[offset] = record
                    panel = rates.get(record)
                    if panel is None:
                        panel = rates[record] = _rates(*record)
                    board[offset:offset + 5] = panel
        dirty.clear()

        # One lookup per requested position, including exceptions and repeats.
        packed = bytes(items).translate(board)
        answer = replies.get(packed)
        if answer is None:
            answer = replies[packed] = tuple(packed)
        output.append(answer)
    return tuple(output)


def _snapshot(clubs):
    return tuple((_SLOTS[i] + "_" + name, value)
                 for i, row in enumerate(clubs)
                 for name, value in zip(_FIELDS, row))


def _match(clubs, home, away, h, a, final):
    for slot, side, scored, conceded in ((home, 1, h, a), (away, 2, a, h)):
        row = clubs[slot]
        row[6:] = [0 if final else side, scored, conceded]
        if final:
            outcome = 0 if scored > conceded else 2 if scored < conceded else 1
            row[3 * (side - 1) + outcome] += 1


def _publish(clubs, previous, frames, items):
    now = _snapshot(clubs)
    changes = tuple(pair for pair, old in zip(now, previous) if pair[1] != old[1])
    frames.append((changes, tuple(items)))
    return now


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def shuffled(seq):
        pool = list(seq)
        return [pool.pop(pick(len(pool))) for _ in range(len(pool))]

    def half_goals():
        return (0, 0, 0, 0, 0, 1, 1, 1, 2, 3)[pick(10)]

    # Circle schedule, followed by the reverse fixtures.
    n = 12
    wheel = shuffled(range(n))
    rounds = []
    for week in range(n - 1):
        games = []
        for j in range(n // 2):
            pair = (wheel[j], wheel[-1 - j])
            games.append(pair[::-1] if (j or week) % 2 else pair)
        rounds.append(shuffled(games))
        wheel.insert(1, wheel.pop())
    rounds.extend([[(b, a) for a, b in games] for games in rounds])

    clubs = [[0] * 9 for _ in range(n)]
    for games in rounds[:8]:
        for home, away in games:
            _match(clubs, home, away, half_goals() + half_goals(),
                   half_goals() + half_goals(), True)
    initial = previous = _snapshot(clubs)
    frames = []
    fixtures = rounds[8]
    for tick in range(36):
        alerts = []
        for i, (home, away) in enumerate(fixtures):
            elapsed = tick - (2 + 2 * (i % 3))
            if elapsed == 0:
                _match(clubs, home, away, 0, 0, False)
            elif 0 < elapsed < 27 and pick(10) == 0:
                h, a = clubs[home][7:]
                if pick(2):
                    h += 1
                else:
                    a += 1
                _match(clubs, home, away, h, a, False)
                for team in (home, away):
                    alerts.extend(range(15 * team, 15 * team + 5))
            elif elapsed == 27:
                _match(clubs, home, away, *clubs[home][7:], True)

        # Three venue screens carry a common ribbon, then a local fixture.
        split = (tick // 2) % 3
        ribbon = [15 * team + 5 * split + m for team in range(n) for m in (0, 1, 4)]
        items = []
        for home, away in fixtures[:3]:
            items.extend(ribbon)
            items.extend(range(15 * home + 5, 15 * home + 10))
            items.extend(range(15 * away + 10, 15 * away + 15))
        items.extend(alerts)
        previous = _publish(clubs, previous, frames, items)
    ordinary = initial, tuple(frames)

    # A results archive requests complete comparisons at half and full time
    # for every fixture, from a blank opening table through the final round.
    clubs = [[0] * 9 for _ in range(n)]
    initial = previous = _snapshot(clubs)
    frames = []
    for games in rounds:
        items = [15 * team + column for pair in games for team in pair for column in range(15)]
        for home, away in games:
            _match(clubs, home, away, half_goals(), half_goals(), False)
        previous = _publish(clubs, previous, frames, items)
        for home, away in games:
            h, a = clubs[home][7:]
            _match(clubs, home, away, h + half_goals(), a + half_goals(), True)
        previous = _publish(clubs, previous, frames, items)
    return {"ordinary": ordinary, "adverse": (initial, tuple(frames))}
