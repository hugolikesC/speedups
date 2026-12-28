"""Find double bookings on a model railway club's exhibition timetable."""

from collections import defaultdict
from itertools import combinations
from operator import add
from random import Random


def label():
    return "Model railway platform clashes after timetable edits"


def inputs(seed):
    rng = Random(seed)
    signs = (
        ("Pier", "Pier Head"), ("Elm Rd", "Elm Road"), ("Bend", "River Bend"),
        ("Quay", "Old Quay"), ("Shops", "East Shops"), ("Mill", "Mill Lane"),
        ("Park", "North Park"), ("Moor Jct", "Moor Junction"),
        ("Lake", "Lake View"), ("Docks", "West Docks"),
    )

    def stop(train, station):
        minutes = rng.randint(3, 6) if station else 480 + 3 * train + rng.randint(0, 2)
        return minutes, rng.randint(2, 4), rng.randint(1, 2)

    def session(broad):
        stations = range(len(signs))
        trains = range(24)
        timetable = [[stop(t, s) for s in stations] for t in trains]
        names = [rng.choice(choices) for choices in signs]
        setup = (tuple(names), tuple(map(tuple, timetable)), 8)
        frames = [((), ())]
        for step in range(1, 20):
            relabel = ()
            if step % 4 == 0:
                s = rng.choice(stations)
                short, long = signs[s]
                names[s] = long if names[s] == short else short
                relabel = ((s, names[s]),)
            edits = []
            if broad:
                # Re-slot half the services and revise a stop on each.
                for t in rng.sample(trains, len(trains) // 2):
                    for s in (0, rng.choice(stations[1:])):
                        timetable[t][s] = stop(t, s)
                        edits.append((t, s, *timetable[t][s]))
            elif not relabel:
                t, s = rng.choice(trains), rng.choice(stations)
                leg, dwell, platform = timetable[t][s]
                if step % 2:
                    platform = 3 - platform
                else:
                    dwell = rng.randint(1, 5)
                timetable[t][s] = leg, dwell, platform
                edits.append((t, s, leg, dwell, platform))
            frames.append((relabel, tuple(edits)))
        return setup, tuple(frames)

    return {"local": session(False), "turnover": session(True)}


def direct(payload):
    (names, timetable, k), frames = payload
    names = list(names)
    runs = list(map(list, timetable))
    replies = []
    for relabel, edits in frames:
        for s, text in relabel:
            names[s] = text
        for t, s, leg, dwell, platform in edits:
            runs[t][s] = leg, dwell, platform

        # Compare only visits assigned to the same platform at the same station.
        bookings = defaultdict(list)
        clashes = []
        for t, run in enumerate(runs):
            departure = 0
            for s, (leg, dwell, platform) in enumerate(run):
                arrival = departure + leg
                departure = arrival + dwell
                peers = bookings[s, platform]
                for other, start, end in peers:
                    if start < departure and arrival < end:
                        lo = max(start, arrival)
                        hi = min(end, departure)
                        clashes.append((lo - hi, s, other, t, platform, lo, hi))
                peers.append((t, arrival, departure))
        clashes.sort()
        replies.append(tuple((names[s], p, a, b, lo, hi)
                             for _, s, a, b, p, lo, hi in clashes[:k]))
    return tuple(replies)


def _program(engine, timetable):
    graph = engine.graph()
    handles, targets = [], []
    for run in timetable:
        previous = None
        for leg, dwell, platform in run:
            duration, wait, track = graph.input(leg), graph.input(dwell), graph.input(platform)
            handles.append((duration, wait, track))
            arrival = duration if previous is None else graph.call(add, previous, duration)
            previous = graph.call(add, arrival, wait)
            targets.extend((arrival, previous, track))
    return graph.compile(*targets), handles


def _overlap(first, second):
    a, b, platform = first
    c, d, other = second
    if platform != other:
        return 0
    return max(0, min(b, d) - max(a, c))


def integrated(engine, payload):
    (names, timetable, k), frames = payload
    names = list(names)
    width = len(names)
    schedule, handles = _program(engine, timetable)
    # Rank IDs follow station order, then the two train numbers in order.
    pairs = []
    incident = [[] for _ in handles]
    for s in range(width):
        for i, j in combinations(range(s, len(handles), width), 2):
            incident[i].append(len(pairs))
            incident[j].append(len(pairs))
            pairs.append((i, j))

    prior = None
    replies = []
    for relabel, edits in frames:
        for s, text in relabel:
            names[s] = text
        changes = {}
        for t, s, leg, dwell, platform in edits:
            duration, wait, track = handles[t * width + s]
            changes[duration] = leg
            changes[wait] = dwell
            changes[track] = platform
        if changes or prior is None:
            # Group each graph target triple as arrival, departure, platform.
            values = iter(schedule.apply(changes))
            visits = list(zip(values, values, values))
        else:
            visits = prior
        updates = []
        if prior is None:
            scores = [_overlap(visits[i], visits[j]) for i, j in pairs]
            ranking = engine.rank(tuple(scores), k)
        elif edits:
            affected = set()
            for pos, visit in enumerate(visits):
                if visit != prior[pos]:
                    affected.update(incident[pos])
            for slot in affected:
                i, j = pairs[slot]
                score = _overlap(visits[i], visits[j])
                if score != scores[slot]:
                    scores[slot] = score
                    updates.append((slot, score))
        prior = visits
        answer = []
        for slot in ranking.apply(tuple(updates)):
            if not scores[slot]:
                break
            i, j = pairs[slot]
            start, end, platform = visits[i]
            lo = max(start, visits[j][0])
            hi = min(end, visits[j][1])
            answer.append((names[i % width], platform, i // width, j // width, lo, hi))
        replies.append(tuple(answer))
    return tuple(replies)
