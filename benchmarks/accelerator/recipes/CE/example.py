"""Preview the qualifying places for a local five-a-side league."""

from random import Random


def label():
    return "Five-a-side league schedule and qualifying places"


def _prediction(rng):
    if rng.randrange(8) == 0:
        return None, None
    return rng.randrange(5), rng.randrange(5)


def _scenarios(rng, venue_count, game_count, turnover):
    venues = range(venue_count)
    games = range(game_count)
    assignment = list(venues)
    frames = [((), (), ())]
    for step in range(1, 20):
        if turnover:
            rng.shuffle(assignment)
            revised, moved, scored = venues, venues, games
        else:
            revised = rng.sample(venues, 1) if step % 3 == 0 else ()
            if step % 4 == 0:
                a, b = rng.sample(venues, 2)
                assignment[a], assignment[b] = assignment[b], assignment[a]
                moved = (a, b)
            else:
                moved = rng.sample(venues, 1) if step % 2 == 0 else ()
            scored = rng.sample(games, rng.randint(1, 3))
        frames.append((
            tuple((v, rng.randint(2, 5)) for v in revised),
            tuple((p, assignment[p], rng.randint(1, 4)) for p in moved),
            tuple((m, *_prediction(rng)) for m in scored),
        ))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    n, k, venues = 128, 16, 8
    teams = list(range(n))
    history = []
    for _ in range(10):
        rng.shuffle(teams)
        for i in range(0, n, 2):
            history.append((teams[i], teams[i + 1], rng.randrange(5), rng.randrange(5)))

    # Each group has two pitches for two consecutive slots.
    rng.shuffle(teams)
    fixtures = []
    for p in range(venues):
        a, b, c, d = teams[4 * p:4 * p + 4]
        fixtures.extend(((p, 0, a, b), (p, 0, c, d), (p, 1, a, c), (p, 1, b, d)))
    closing = tuple(rng.randint(2, 5) for _ in range(venues))
    bookings = tuple((p, rng.randint(1, 4)) for p in range(venues))
    predictions = tuple(_prediction(rng) for _ in fixtures)
    setup = (n, k, tuple(history), closing, bookings, tuple(fixtures), predictions)
    return {
        "local": (setup, _scenarios(rng, venues, len(fixtures), False)),
        "turnover": (setup, _scenarios(rng, venues, len(fixtures), True)),
    }


def _award(points, a, b, x, y):
    if x > y:
        points[a] += 3
    elif x < y:
        points[b] += 3
    else:
        points[a] += 1
        points[b] += 1


def _standings(n, history):
    points = [0] * n
    for a, b, x, y in history:
        _award(points, a, b, x, y)
    return points


def direct(payload):
    (n, k, history, limits, plan, games, guesses), frames = payload
    base = _standings(n, history)
    closing, bookings, scores = list(limits), list(plan), list(guesses)
    replies = []
    for revised, moved, scored in frames:
        for v, last in revised:
            closing[v] = last
        for p, v, start in moved:
            bookings[p] = v, start
        for m, x, y in scored:
            scores[m] = x, y

        points = base.copy()
        for (p, offset, a, b), (x, y) in zip(games, scores):
            v, start = bookings[p]
            if x is not None and start + offset <= closing[v]:
                _award(points, a, b, x, y)
        leaders = sorted(range(n), key=points.__getitem__, reverse=True)[:k]
        replies.append(tuple((team, points[team]) for team in leaders))
    return tuple(replies)


def _rounds(venue, start, *closing):
    return max(0, min(2, closing[venue] - start + 1))


def _credit(rounds, offset, us, them):
    if offset >= rounds or us is None:
        return 0
    return 3 if us > them else int(us == them)


def _total(*points):
    return sum(points)


def integrated(engine, payload):
    (n, k, history, limits, plan, games, guesses), frames = payload
    points = _standings(n, history)
    board = engine.rank(tuple(points), k)

    graph = engine.graph()
    closing = tuple(map(graph.input, limits))
    bookings = [(graph.input(v), graph.input(start)) for v, start in plan]
    scores = [(graph.input(x), graph.input(y)) for x, y in guesses]
    offsets = graph.input(0), graph.input(1)
    rounds = [graph.call(_rounds, v, start, *closing) for v, start in bookings]
    contributions = {}
    for (p, offset, a, b), (x, y) in zip(games, scores):
        terms = rounds[p], offsets[offset]
        contributions.setdefault(a, []).append(graph.call(_credit, *terms, x, y))
        contributions.setdefault(b, []).append(graph.call(_credit, *terms, y, x))
    # Preserve the correspondence between graph targets and league IDs.
    active = tuple(contributions)
    targets = [graph.call(_total, graph.input(points[t]), *contributions[t])
               for t in active]
    totals = graph.compile(*targets)

    replies = []
    for revised, moved, scored in frames:
        edits = {closing[v]: last for v, last in revised}
        for p, v, start in moved:
            venue, slot = bookings[p]
            edits[venue], edits[slot] = v, start
        for m, x, y in scored:
            home, away = scores[m]
            edits[home], edits[away] = x, y

        projected = totals.apply(edits)
        patch = tuple((t, value) for t, value in zip(active, projected)
                      if points[t] != value)
        leaders = board.apply(patch)
        for t, value in patch:
            points[t] = value
        replies.append(tuple((team, points[team]) for team in leaders))
    return tuple(replies)
