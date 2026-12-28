"""Choose the fixtures shown on a local league's results board."""

from random import Random


def label():
    return "Local league fixture spotlight"


def _key(game):
    _, _, _, listed, ground, slot, venue, phase, home, away = game
    if phase == "scheduled":
        return phase, slot, slot != listed or venue != ground
    return phase, slot, abs(home - away)


def _priority(game):
    _, _, _, listed, ground, slot, venue, phase, home, away = game
    if phase == "scheduled":
        base = 20000 if slot != listed or venue != ground else 10000
        return base + 99 - slot
    closeness = 99 - abs(home - away)
    if phase == "live":
        return 30000 + 100 * closeness + 99 - slot
    return 100 * slot + closeness


def direct(payload):
    (count, opening), frames = payload
    games = list(opening)
    scores = list(map(_priority, opening))
    positions = range(len(games))
    leaders = ()
    answers = []
    for batch in frames:
        refresh = not leaders
        cutoff = scores[leaders[-1]] if leaders else 0
        for game in batch:
            i = game[0]
            games[i] = game
            points = _priority(game)
            old = scores[i]
            if points != old:
                scores[i] = points
                if old >= cutoff or points >= cutoff:
                    refresh = True
        if refresh:
            leaders = sorted(positions, key=scores.__getitem__, reverse=True)[:count]
        answers.append(tuple(games[i] for i in leaders))
    return tuple(answers)


def integrated(engine, payload):
    (count, opening), frames = payload
    project = engine.map(_priority, key=_key)
    initial = project.apply(opening)
    board = engine.rank(initial, count)
    games = list(opening)
    scores = list(initial)
    answers = []
    for batch in frames:
        replacements = []
        for game, points in zip(batch, project.apply(batch)):
            i = game[0]
            games[i] = game
            if points != scores[i]:
                scores[i] = points
                replacements.append((i, points))
        leaders = board.apply(tuple(replacements))
        answers.append(tuple(games[i] for i in leaders))
    return tuple(answers)


def inputs(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def shuffle(seq):
        values = list(seq)
        for i in range(len(values) - 1, 0, -1):
            j = draw(i + 1)
            values[i], values[j] = values[j], values[i]
        return values

    # A single round robin, with two kickoff periods at eight venues.
    teams = shuffle(range(1, 33))
    fixtures = []
    for week in range(31):
        for j, place in enumerate(shuffle(range(16))):
            home, away = teams[j], teams[-1-j]
            if draw(2):
                home, away = away, home
            slot, venue = 2 * week + place // 8, 1 + place % 8
            fixtures.append((len(fixtures), home, away, slot, venue, slot, venue,
                             "scheduled", 0, 0))
        teams = [teams[0], teams[-1], *teams[1:-1]]
    opening = tuple(fixtures)
    setup = (6, opening)

    def move(game, slot, venue):
        return game[:5] + (slot, venue) + game[7:]

    def report(game, phase, goals):
        return game[:7] + (phase, game[8] + draw(goals), game[9] + draw(goals))

    # Ground changes and score feeds for the first six kickoff periods.
    local = [()]
    for slot in range(6):
        wave = shuffle(g for g in opening if g[5] == slot)
        a, b = wave[:2]
        wave[0], wave[1] = move(a, slot, b[6]), move(b, slot, a[6])
        local.append(tuple(wave[:2]))
        for phase, goals in (("live", 1), ("live", 3), ("live", 2), ("final", 2)):
            wave = [report(game, phase, goals) for game in wave]
            local.append(tuple(wave))

    # Weekly imports replace the completed round and the next six rounds
    # of provisional bookings. Half the bookings are flexible in each round.
    turnover = [()]
    calendar = list(opening)
    for week in range(18):
        first = week * 16
        batch = [report(g, "final", 6) for g in calendar[first:first+16]]
        for offset in range(1, 7):
            start = first + offset * 16
            block = list(opening[start:start+16])
            flexible = shuffle(range(16))[:8]
            for i, j in zip(flexible, shuffle(flexible)):
                donor = opening[start + j]
                block[i] = move(block[i], donor[3], donor[4])
            calendar[start:start+16] = block
            batch.extend(block)
        turnover.append(tuple(batch))

    return {"local": (setup, tuple(local)), "turnover": (setup, tuple(turnover))}
