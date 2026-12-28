"""Choose the next three court handovers for a basketball tournament desk."""

import random


_RESET = 4
_DESKS = 3
_EVENTS = b"11222233aabbbbcc........rrrrrrttttffff"


def label():
    return "Basketball court handovers after live score and venue changes"


def _score(tape):
    count = tape.count
    home = count(b"1") + 2 * count(b"2") + 3 * count(b"3")
    away = count(b"a") + 2 * count(b"b") + 3 * count(b"c")
    return home, away


def _add(left, right):
    return left[0] + right[0], left[1] + right[1]


def _reserve(points):
    margin = abs(points[0] - points[1])
    if margin == 0:
        return 12
    return 6 if margin <= 3 else 0


def _delays(job, read):
    _, tip, court, spare, walk = job
    main = read(court) - tip
    if main > 0 and spare is not None:
        return main, read(spare) + walk - tip
    return main, main


def _priority(delays):
    main, other = delays
    return main + 2 * max(0, min(main, other))


def direct(payload):
    replies = []
    for games, jobs in payload:
        ready = {court: end + _RESET + _reserve(_score(tape))
                 for court, end, tape in games}
        read = ready.__getitem__
        ordered = sorted(jobs, key=lambda job: _priority(_delays(job, read)), reverse=True)
        replies.append(tuple(ordered[:_DESKS]))
    return tuple(replies)


def integrated(engine, payload):
    reports = {}
    queue = engine.watch(_delays, {}).then(_priority).top(_DESKS)
    replies = []
    for games, jobs in payload:
        ready = {}
        for court, end, tape in games:
            if court not in reports:
                reports[court] = engine.documents(_score, _add).then(_reserve)
            ready[court] = end + _RESET + reports[court].apply(tape)
        positions = queue.apply(jobs, ready)
        replies.append(tuple(jobs[i] for i in positions))
    return tuple(replies)


def _session(rng, slot):
    courts = [hall + str(i) for hall in "ABCD" for i in range(1, 5)]
    rng.shuffle(courts)
    # Ten scheduled rounds per day during a weekend tournament.
    end = 600 + (slot // 10) * 1440 + (slot % 10) * 75
    games = []
    for court in courts:
        tape = bytes(rng.choices(_EVENTS, k=rng.randint(155, 205)))
        games.append((court, end + rng.randint(-3, 4), tape))

    jobs = []
    for i, court in enumerate(courts[:-4]):
        spare = rng.choice(courts[-4:]) if rng.randrange(4) else None
        walk = 0 if spare is None else (2 if spare[0] == court[0] else 6)
        jobs.append((f"R{slot + 1}-{i + 1}", end + rng.randint(5, 15), court, spare, walk))
    return games, jobs


def _local(rng):
    games, jobs = _session(rng, 0)
    frames = [(tuple(games), tuple(jobs))]
    for t in range(1, 20):
        for i in rng.sample(range(len(games)), rng.randint(1, 4)):
            court, end, tape = games[i]
            if rng.randrange(8) == 0:
                # A correction replaces an earlier event on the scorer's tape.
                j = rng.randrange(len(tape))
                tape = tape[:j] + bytes([rng.choice(_EVENTS)]) + tape[j + 1:]
            else:
                tape += bytes(rng.choices(_EVENTS, k=rng.randint(1, 4)))
            games[i] = court, end, tape
        if t % 4 == 0:
            i = rng.randrange(len(jobs))
            code, tip, court, spare, walk = jobs[i]
            jobs[i] = code, tip + rng.randint(1, 5), court, spare, walk
        if t % 7 == 0:
            # Swap two assignments across halls, including their alternate routes.
            i = rng.randrange(len(jobs))
            j = rng.choice([j for j, job in enumerate(jobs) if job[2][0] != jobs[i][2][0]])
            a, b = jobs[i], jobs[j]
            jobs[i], jobs[j] = a[:2] + b[2:], b[:2] + a[2:]
        frames.append((tuple(games), tuple(jobs)))
    return tuple(frames)


def inputs(seed):
    rng = random.Random(seed)
    local = _local(rng)
    turnover = []
    for slot in range(20):
        games, jobs = _session(rng, slot)
        turnover.append((tuple(games), tuple(jobs)))
    return {"local": local, "turnover": tuple(turnover)}
