"""Prioritize scene changes for a theatre's next technical rehearsal."""

from heapq import nlargest
from operator import add
from random import Random


def label():
    return "Choose rehearsal cues by scene change overrun"


def inputs(seed):
    rng = Random(seed)

    def measured():
        return 5 * rng.randint(2, 7), 5 * rng.randint(2, 7)

    # Each piece has separate times for taking it out and bringing it in.
    wagons = range(24)
    drops = range(24, 40)
    pieces = tuple(measured() for _ in range(40))
    plans = tuple((*rng.sample(wagons, 2), *rng.sample(drops, 2))
                  for _ in range(80))
    # Cue sheet order breaks ties. Windows come from different productions.
    cues = tuple((rng.randrange(len(plans)), 5 * rng.randint(6, 14))
                 for _ in range(960))
    setup = pieces, plans, cues, 12

    def reports(low, high):
        frames = [()]  # The first rehearsal list precedes the new timings.
        for _ in range(15):
            touched = rng.sample(range(len(pieces)), rng.randint(low, high))
            frames.append(tuple((piece, measured()) for piece in touched))
        return tuple(frames)

    return {"local": (setup, reports(1, 2)), "turnover": (setup, reports(20, 36))}


def direct(payload):
    (pieces, plans, cues, k), frames = payload
    times = list(pieces)
    answers = []
    for report in frames:
        for piece, pair in report:
            times[piece] = pair
        durations = [
            max(times[a][0] + times[b][1], times[c][0] + times[d][1])
            for a, b, c, d in plans
        ]
        scores = [durations[p] - window for p, window in cues]
        winners = nlargest(k, range(len(scores)), key=scores.__getitem__)
        answers.append(tuple((i, scores[i]) for i in winners))
    return tuple(answers)


def integrated(engine, payload):
    (pieces, plans, cues, k), frames = payload
    graph = engine.graph()
    slots = [(graph.input(out), graph.input(incoming)) for out, incoming in pieces]
    targets = []
    for a, b, c, d in plans:
        deck = graph.call(add, slots[a][0], slots[b][1])
        fly = graph.call(add, slots[c][0], slots[d][1])
        targets.append(graph.call(max, deck, fly))
    schedule = graph.compile(*targets)
    previous = schedule.apply({})

    uses = [[] for _ in plans]
    for i, (p, window) in enumerate(cues):
        uses[p].append((i, window))
    ranking = engine.rank(tuple(previous[p] - window for p, window in cues), k)

    answers = []
    for report in frames:
        edits = {slot: value for piece, pair in report
                 for slot, value in zip(slots[piece], pair)}
        current = schedule.apply(edits)
        # A faster deck change can be hidden by a slower fly change.
        updates = ()
        if current != previous:
            updates = tuple((i, seconds - window)
                            for p, seconds in enumerate(current)
                            if seconds != previous[p]
                            for i, window in uses[p])
        winners = ranking.apply(updates)
        answers.append(tuple((i, current[cues[i][0]] - cues[i][1]) for i in winners))
        previous = current
    return tuple(answers)
