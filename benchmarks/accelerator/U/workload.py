"""Select evenly matched fixture proposals for a league broadcast desk."""

from random import Random


def label():
    return "League fixture balance shortlist"


def k():
    return 8


def _form(club, read):
    played = read(f"g{club}")
    if played == 0:
        return read(f"r{club}")
    earned = 10000 * read(f"p{club}")
    if played < 5:
        return (earned + 3 * (5 - played) * read(f"r{club}") + 7) // 15
    possible = 3 * played
    return (earned + possible // 2) // possible


def score(item, read):
    return 10000 - abs(_form(item >> 5, read) - _form(item & 31, read))


def post(value):
    if value >= 9500:
        return 5
    if value >= 9000:
        return 4
    if value >= 8000:
        return 3
    return 2 if value >= 7000 else 1


def _scan(items, form, bits, limit):
    best, good, fair, weak, last = [], [], [], [], []
    used = 0
    for pos, fixture in enumerate(items):
        home, away = fixture >> 5, fixture & 31
        used |= bits[home] | bits[away]
        gap = abs(form[home] - form[away])
        if gap <= 500:
            best.append(pos)
            if len(best) == limit:
                # Every later maximum loses the tie on position.
                return items[:pos + 1], True, used, tuple(best)
        elif gap <= 1000:
            good.append(pos)
        elif gap <= 2000:
            fair.append(pos)
        elif gap <= 3000:
            weak.append(pos)
        else:
            last.append(pos)
    for bucket in (good, fair, weak, last):
        best.extend(bucket[:limit - len(best)])
        if len(best) == limit:
            break
    return items, False, used, tuple(best)


def special(payload):
    initial, frames = payload
    fields = dict(initial)
    read = fields.__getitem__
    form = [0] * 32
    bits = tuple(1 << club for club in range(32))
    for name in fields:
        if name[0] == "g":
            club = int(name[1:])
            form[club] = _form(club, read)

    recent = []
    answers = []
    limit = k()
    for changes, items in frames:
        if changes:
            dirty = {}
            for name, value in changes:
                if fields[name] != value:
                    fields[name] = value
                    dirty[int(name[1:])] = None
            changed = 0
            for club in dirty:
                new = _form(club, read)
                if new != form[club]:
                    changed |= bits[club]
                    form[club] = new
            if changed:
                recent = [entry for entry in recent if not entry[2] & changed]

        for index, (key, saturated, _, answer) in enumerate(recent):
            if (items[:len(key)] if saturated else items) == key:
                if index:
                    recent.insert(0, recent.pop(index))
                break
        else:
            record = _scan(items, form, bits, limit)
            recent.insert(0, record)
            if len(recent) > 3:
                recent.pop()
            answer = record[3]
        answers.append(answer)
    return tuple(answers)


def _calendar(rng, first):
    """Two legs, with the home and away sides reversed in the return leg."""
    ring = list(range(first, first + 12))
    rng.shuffle(ring)
    rounds = []
    for week in range(11):
        games = []
        for j in range(6):
            a, b = ring[j], ring[-1 - j]
            games.append((a, b) if (j or week) % 2 else (b, a))
        rounds.append(games)
        ring.insert(1, ring.pop())
    return rounds + [[(b, a) for a, b in games] for games in rounds]


def _stream(rng, cup):
    prior = [rng.randint(2500, 7500) for _ in range(24)]
    played = [0] * 24
    points = [0] * 24
    east, west = _calendar(rng, 0), _calendar(rng, 12)

    def results(games):
        changes = []
        for home, away in games:
            draw = rng.randrange(10000)
            win = 4200 + (prior[home] - prior[away]) // 2
            if draw < win:
                gains = (3, 0)
            elif draw < win + 2500:
                gains = (1, 1)
            else:
                gains = (0, 3)
            for team, gain in zip((home, away), gains):
                played[team] += 1
                points[team] += gain
                changes.extend(((f"g{team}", played[team]), (f"p{team}", points[team])))
        return tuple(changes)

    if not cup:
        for games in east[:3]:
            results(games)
    initial = tuple(
        pair for c in range(24)
        for pair in ((f"g{c}", played[c]), (f"p{c}", points[c]), (f"r{c}", prior[c]))
    )

    frames = []
    if cup:
        cross = [32 * a + b for a in range(24) for b in range(24)
                 if a // 12 != b // 12]
        for a, b in zip(east, west):
            changes = results(a + b)
            choices = rng.sample(cross, rng.randint(144, 240))
            # Some pairings are also offered in a second broadcast window.
            choices.extend(rng.sample(choices, 8))
            frames.append((changes, tuple(choices)))
    else:
        boards = []
        for league in (east, west):
            choices = [32 * a + b for games in league for a, b in games]
            rng.shuffle(choices)
            boards.append(choices)
        main, alternate = boards
        for week in range(5):
            games = east[3 + week]
            frames.append(((), tuple(main)))
            frames.append((results(west[week][:1]), tuple(main)))
            frames.append((results(games[:1]), tuple(main)))
            frames.append(((), tuple(main)))
            frames.append(((), tuple(main)))
            frames.append((results(games[1:2]), tuple(main)))
            frames.append((results(west[week][1:]), tuple(alternate[:66])))
            frames.append((results(games[2:]), tuple(alternate)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _stream(rng, False), "adverse": _stream(rng, True)}
