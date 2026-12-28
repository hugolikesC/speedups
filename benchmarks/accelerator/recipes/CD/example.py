"""Flag the next games most likely to need a later tipoff."""

from random import Random


LIMIT = 3
WARMUP = 3
STEP = 5


def label():
    return "League desk - next round tipoff delays"


def _session(rng, busy):
    # Each group of four teams plays two opening games in the same hall.
    halls = tuple(i // 4 for i in range(24))
    n = len(halls)
    opening = tuple((600 + rng.randrange(7), rng.randrange(1, 6), rng.randrange(1, 6))
                    for _ in halls)
    scores = [[a, b] for _, a, b in opening]
    courts = list(range(n))
    times = [rng.choice((620, 625, 630)) for _ in halls]
    # The winners play each other, and so do the other two teams.
    fixtures = tuple((i - i % 2, i - i % 2 + 1, i, times[i]) for i in range(n))
    frames = [((), ())]
    for revision in range(1, 24):
        updates = []
        for court in rng.sample(range(n), 12 if busy else 1):
            scores[court][rng.randrange(2)] += rng.choice((1, 1, 2))
            updates.append((court, *scores[court]))

        revised = []
        if revision % (3 if busy else 8) == 1:
            i = rng.randrange(n)
            j = rng.choice([j for j in range(n) if halls[courts[j]] != halls[courts[i]]])
            courts[i], courts[j] = courts[j], courts[i]
            revised.extend((i, j))
        if revision % (2 if busy else 6) == 0:
            i = rng.randrange(n)
            times[i] += STEP if times[i] < 630 else -STEP
            if i not in revised:
                revised.append(i)
        moves = tuple((i, courts[i], times[i]) for i in revised)
        frames.append((tuple(updates), moves))
    return (halls, opening, fixtures), tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _session(rng, False), "turnover": _session(rng, True)}


def _finish(start, home, away):
    # The desk reserves an overtime block while the score is tied.
    return start + (16 if home == away else 12)


def _ready(halls, court, left, right, free, end_left, end_right):
    hall = halls[court]
    return max(free + 5,
               end_left + (4 if halls[left] == hall else 8),
               end_right + (4 if halls[right] == hall else 8))


def _missing(minutes):
    return max(0, WARMUP - minutes)


def _round_up(delay):
    return (delay + STEP - 1) // STEP * STEP


def direct(payload):
    (halls, opening, fixtures), frames = payload
    ends = [_finish(*game) for game in opening]
    schedule = [(court, tip) for _, _, court, tip in fixtures]
    reports = []
    for scores, moves in frames:
        for court, home, away in scores:
            ends[court] = _finish(opening[court][0], home, away)
        for i, court, tip in moves:
            schedule[i] = court, tip
        delays = []
        for i, (left, right, _, _) in enumerate(fixtures):
            court, tip = schedule[i]
            ready = _ready(halls, court, left, right, ends[court], ends[left], ends[right])
            short = ready + WARMUP - tip
            delays.append(_round_up(short) if short > 0 else 0)
        leaders = sorted(range(len(delays)), key=delays.__getitem__, reverse=True)[:LIMIT]
        reports.append(tuple((i, delays[i]) for i in leaders if delays[i]))
    return tuple(reports)


def integrated(engine, payload):
    (halls, opening, fixtures), frames = payload
    n = len(opening)
    count = n + len(fixtures)
    # Two editable fields per question. Court numbers identify the opening
    # games. The remaining questions represent upcoming fixtures.
    initial = (tuple(x for _, a, b in opening for x in (a, b))
               + tuple(x for _, _, c, t in fixtures for x in (c, t)))

    def compute(q, read, ask):
        if q < n:
            return _finish(opening[q][0], read(2 * q), read(2 * q + 1))
        left, right, _, _ = fixtures[q - n]
        court = read(2 * q)
        ready = _ready(halls, court, left, right, ask(court), ask(left), ask(right))
        return read(2 * q + 1) - ready

    queries = engine.queries(initial, count, compute)
    requests = tuple(range(n, count))
    priority = engine.map(_missing).then(_round_up).top(LIMIT)
    reports = []
    for scores, moves in frames:
        edits = {}
        for c, a, b in scores:
            edits[2 * c] = a
            edits[2 * c + 1] = b
        for i, court, tip in moves:
            pos = 2 * (n + i)
            edits[pos] = court
            edits[pos + 1] = tip
        minutes = queries.apply(edits, requests)
        leaders = priority.apply(minutes)
        # top returns positions. Recover delays for only the selected rows.
        reports.append(tuple((i, _round_up(_missing(minutes[i])))
                             for i in leaders if minutes[i] < WARMUP))
    return tuple(reports)
