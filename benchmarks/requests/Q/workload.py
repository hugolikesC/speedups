"""Connection planning against changing arrival forecasts and walking times."""
import random


def timetable(outbound):
    """Fixed trips (departure, origin, destination, duration) and passenger searches."""
    start = 1200 if outbound else 360  # 20:00 or 06:00, in minutes after midnight.
    trips = []

    def line(src, dst, first, headway, runs, duration):
        for k in range(runs):
            trips.append((start + first + k * headway, src, dst, duration))

    # Stop 0 is the city terminal or airport. Interchanges 1–4 serve stops 5–12.
    for i in range(8):
        local, hub, other = 5 + i, 1 + i % 4, 1 + (i + 1) % 4
        if outbound:
            line(hub, local, 24 + i % 5, 12, 13, 12 + i % 3)
            line(other, local, 29 + i % 5, 15, 10, 14 + i % 3)
        else:
            line(local, hub, i % 4, 12, 12, 12 + i % 3)
            line(local, other, 4 + i % 4, 24, 6, 12 + i % 2)
    for h in range(4):
        if outbound:
            line(0, h + 1, 2 * h, 9, 17, 14 + h % 3)
            line(h + 1, 1 + (h - 1) % 4, 23 + 3 * h, 18, 8, 10)
        else:
            line(h + 1, 0, 15 + (5 * h) % 12, 12, 13, 15 + h // 2)
        line(h + 1, 1 + (h + 1) % 4, 18 + 3 * h, 18, 8, 9 + h % 2)

    # Children must have lower question numbers. Inbound searches look forward
    # from a boarding time. Outbound searches work back from a deadline.
    trips.sort(reverse=not outbound)
    offsets = range(30, 181, 6) if outbound else range(0, 145, 6)
    searches = tuple((stop, start + t) for stop in range(5, 13) for t in offsets)
    return tuple(trips), searches


def _planner(trips, searches, outbound):
    n = len(trips)
    groups = [[] for _ in range(13)]
    for i, (departure, src, dst, _) in enumerate(trips):
        groups[dst if outbound else src].append((departure, i))
    boards = tuple(tuple(reversed(row)) for row in groups)

    def earliest(q, read, ask):
        """Earliest airport arrival after taking a trip, or from a passenger start."""
        if q < n:
            arrival = read(q)
            if arrival is None:
                return None
            stop = trips[q][2]
            if stop == 0:
                return arrival
            ready = arrival + read(n + stop - 1)
        else:
            stop, ready = searches[q - n]
        best = None
        for departure, leg in boards[stop]:
            if departure < ready:
                continue
            if best is not None and departure >= best:
                break
            finish = ask(leg)
            if finish is not None and (best is None or finish < best):
                best = finish
        return best

    def latest(q, read, ask):
        """Latest city departure to catch a particular leg or meet a deadline."""
        if q < n:
            departure, stop, _, _ = trips[q]
            if stop == 0:
                return departure
            deadline = departure - read(n + stop - 1)
        else:
            stop, deadline = searches[q - n]
        best = None
        for departure, leg in boards[stop]:
            if departure >= deadline:
                continue
            if best is not None and departure <= best:
                break
            # The parent checks this leg's availability. The child computes
            # the best prefix reaching the leg in time to board it.
            arrival = read(leg)
            if arrival is None or arrival > deadline:
                continue
            leave = ask(leg)
            if leave is not None and (best is None or leave > best):
                best = leave
        return best

    return latest if outbound else earliest


def _sample(draw, items, size):
    # Stable traversal plus Random.random() keeps sampling independent of the
    # implementation of random.sample and of hash iteration order.
    return tuple(sorted(items, key=lambda _: draw())[:size])


def _airport(draw):
    trips, searches = timetable(False)
    n = len(trips)
    initial = tuple(d + run + (int(draw() * 4) if d > 390 else 0)
                    for d, _, _, run in trips) + (3, 3, 4, 3)
    bus = trips.index((360, 5, 1, 12))
    first = trips.index((375, 1, 0, 15))
    backup = trips.index((380, 2, 0, 15))
    # A one-minute slip misses the first train. Its forecast then changes
    # while it is inaccessible, before the bus recovers.
    opening = ({}, {bus: 373}, {backup: None}, {first: 391},
               {bus: 372}, {first: 390, backup: 395})
    questions = range(n, n + len(searches))
    regulars = _sample(draw, questions, 48)
    frames = []
    for t in range(96):
        if t < len(opening):
            edits = opening[t]
        elif t % 16 == 0:
            edits = {}
        elif t % 10 == 0:
            edits = {n + int(draw() * 4): 2 + int(draw() * 5)}
        else:
            edits = {}
            for i in _sample(draw, range(n), 1 + int(draw() * 3)):
                d, _, _, run = trips[i]
                edits[i] = None if draw() < 0.04 else d + run + int(draw() * 10)
        visitors = _sample(draw, questions, 32)
        demand = _sample(draw, regulars + visitors, 80) + visitors[:4]
        if t < len(opening):
            demand = (n,) + demand  # Stop 5 at 06:00.
        frames.append((edits, () if t in (21, 63) else demand))
    return initial, len(questions) + n, _planner(trips, searches, False), frames


def _evening(draw):
    trips, searches = timetable(True)
    n = len(trips)
    first = trips.index((1200, 0, 1, 14))
    arrivals = [d + run + (int(draw() * 5) if d > 1230 else 0)
                for d, _, _, run in trips]
    arrivals[first] = 1221
    initial = tuple(arrivals) + (3, 4, 3, 2)
    # The first service just makes a connection. A later arrival loses it,
    # then a shorter platform walk restores it.
    opening = ({}, {first: 1222}, {n: 2})
    questions = range(n, n + len(searches))
    frames = []
    for t in range(80):
        if t < len(opening):
            edits = opening[t]
        elif t % 13 == 0:
            edits = {}
        else:
            # Refresh two traffic corridors or the whole network. Conditions
            # affect a group of trips, with a smaller per-vehicle variation.
            hubs = _sample(draw, range(1, 5), 2 if t % 4 else 4)
            delay = {hub: int(draw() * 11) for hub in hubs}
            edits = {}
            for i, (d, src, dst, run) in enumerate(trips):
                hub = src if src else dst
                if hub in delay:
                    edits[i] = None if draw() < 0.04 else d + run + delay[hub] + int(draw() * 4)
            if t % 7 == 0:
                edits[n + hubs[0] - 1] = 2 + int(draw() * 5)
        demand = _sample(draw, questions, 112)
        demand += demand[:8]
        if t < len(opening):
            demand = (n + searches.index((5, 1236)),) + demand
        frames.append((edits, () if t in (20, 51) else demand))
    return initial, len(questions) + n, _planner(trips, searches, True), frames


def cases(seed: int) -> dict[str, tuple]:
    draw = random.Random(seed).random
    return {"airport-arrivals": _airport(draw), "evening-deadlines": _evening(draw)}
