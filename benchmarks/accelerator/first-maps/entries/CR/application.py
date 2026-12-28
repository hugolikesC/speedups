"""Club form cells for an ice hockey standings board."""


def label():
    return "Ice hockey form and standings points by club"


def unique(seed, n):
    rows = []
    for game in range((n + 1) // 2):
        league, local = divmod(game, 240)
        round_id, slot = divmod(local, 8)
        # Rotate 15 clubs around one fixed club. Reverse venues on the return leg.
        centre = (round_id + seed) % 15
        home = 15 if slot == 0 else (centre + slot) % 15
        away = (centre - slot) % 15
        if (round_id >= 15) != bool((centre + slot) % 2):
            home, away = away, home

        # Two small goal contributions per side, with a decider on a tie.
        draw = (7309 * seed + 3917 * game + 13 * game * game) % 65521
        h = draw % 4 + (draw // 4) % 4
        a = (draw // 16) % 4 + (draw // 64) % 4
        stage = b'RT'
        if h == a:
            stage = b'OT' if draw & 256 else b'SO'
            if draw & 512:
                h += 1
            else:
                a += 1

        fixture = b'L%02d R%02d C%02d-C%02d ' % (league + 1, round_id + 1,
                                                   home + 1, away + 1)
        final = b' %d-%d %s' % (h, a, stage)
        rows.append(fixture + b'H' + final)
        if len(rows) < n:
            rows.append(fixture + b'A' + final)
    return tuple(rows)


def convert(item):
    _, side, score, stage = item.rsplit(b' ', 3)
    goals, conceded = score.split(b'-')
    if side == b'A':
        goals, conceded = conceded, goals
    margin = int(goals) - int(conceded)
    if margin > 0:
        outcome, points = b'W', 3 if stage == b'RT' else 2
    else:
        outcome, points = b'L', 0 if stage == b'RT' else 1
    return b'%s %s-%s %s  GD %+d  PTS %d' % (
        outcome, goals, conceded, stage, margin, points)


def fast(items):
    # Repeated entire records can also share the suffix extraction.
    dense = len(items) >= 128 and len(set(items[:32])) <= 16
    work = dict.fromkeys(items) if dense else items
    cells = {}
    find = cells.get
    result = []
    append = result.append
    for item in work:
        key = item[-8:]  # H 3-2 OT
        cell = find(key)
        if cell is None:
            goals, conceded = key[2], key[4]
            if key[0] == 65:  # A
                goals, conceded = conceded, goals
            margin = goals - conceded
            stage = key[6:]
            if margin > 0:
                outcome, points = b'W', 3 if stage == b'RT' else 2
            else:
                outcome, points = b'L', 0 if stage == b'RT' else 1
            cell = b'%s %c-%c %s  GD %+d  PTS %d' % (
                outcome, goals, conceded, stage, margin, points)
            cells[key] = cell
        append(cell)
    if dense:
        work.update(zip(work, result))
        return tuple(map(work.__getitem__, items))
    return tuple(result)
