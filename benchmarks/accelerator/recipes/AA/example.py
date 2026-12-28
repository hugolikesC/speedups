"""Pick scene changes to rehearse before the next run of a revue."""

from random import Random


RESERVE = 5
LOOP = 8


def label():
    return "Theatre rehearsal priorities for scene changes"


def _frames(rng, wagons, cues, turnover):
    frames = []
    for session in range(20):
        if turnover or session % 5 == 0:
            order = tuple(rng.sample(range(len(cues)), rng.randint(28, 40)))
        updates = []
        count = len(wagons) if turnover else rng.randrange(2)
        for wagon in rng.sample(range(len(wagons)), count):
            field = rng.randrange(4)
            if field == 0:
                value = rng.randrange(2)
            elif field == 3:
                value = rng.randint(2, 6)
            else:
                value = rng.randint(6, 30)
            updates.append((wagon, field, value))
        count = len(cues) // 3 if turnover else rng.randrange(2)
        music = tuple((cue, rng.randint(32, 72))
                      for cue in rng.sample(range(len(cues)), count))
        frames.append((tuple(updates), music, order))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    wagons = tuple((rng.randrange(2), rng.randint(6, 30), rng.randint(6, 30),
                    rng.randint(2, 6)) for _ in range(16))
    cues = tuple((*rng.sample(range(len(wagons)), 2), rng.randint(15, 55),
                  rng.randint(32, 72)) for _ in range(48))
    setup = wagons, cues, 5
    return {
        "local": (setup, _frames(rng, wagons, cues, False)),
        "turnover": (setup, _frames(rng, wagons, cues, True)),
    }


def direct(payload):
    (wagons, cues, k), frames = payload
    rows = [list(row) for row in wagons]
    bridges = [cue[3] for cue in cues]
    answers = []
    for updates, music, order in frames:
        for wagon, field, value in updates:
            rows[wagon][field] = value
        for cue, seconds in music:
            bridges[cue] = seconds

        moves = [row[1 + row[0]] + row[3] for row in rows]
        candidates = []
        for cue in order:
            outgoing, incoming, fade, _ = cues[cue]
            slack = bridges[cue] - max(moves[outgoing] + moves[incoming], fade)
            if slack < RESERVE:
                candidates.append((cue, slack))
        candidates.sort(key=lambda pair: (RESERVE - pair[1] + LOOP - 1) // LOOP,
                        reverse=True)
        answers.append(tuple(candidates[:k]))
    return tuple(answers)


def _shortfall(slack):
    return max(0, RESERVE - slack)


def _loops(seconds):
    return (seconds + LOOP - 1) // LOOP


def integrated(engine, payload):
    (wagons, cues, k), frames = payload
    first_cue = len(wagons)
    first_bridge = 4 * len(wagons)
    initial = (tuple(x for row in wagons for x in row)
               + tuple(cue[3] for cue in cues))

    def compute(q, read, ask):
        if q < first_cue:
            base = 4 * q
            wing = read(base)
            return read(base + 1 + wing) + read(base + 3)
        cue = q - first_cue
        outgoing, incoming, fade, _ = cues[cue]
        move = ask(outgoing) + ask(incoming)
        return read(first_bridge + cue) - max(move, fade)

    queries = engine.queries(initial, first_cue + len(cues), compute)
    priorities = engine.map(_shortfall).then(_loops).top(k)
    answers = []
    for updates, music, order in frames:
        edits = {4 * wagon + field: value for wagon, field, value in updates}
        for cue, seconds in music:
            edits[first_bridge + cue] = seconds
        slack = queries.apply(edits, tuple(first_cue + cue for cue in order))
        chosen = priorities.apply(slack)
        answers.append(tuple((order[i], slack[i]) for i in chosen
                             if slack[i] < RESERVE))
    return tuple(answers)
