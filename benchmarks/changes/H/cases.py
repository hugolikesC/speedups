"""Two synthetic public transport feeds with changing read dependencies."""
from random import Random


def _ride(origin, read):
    """Follow the posted route to the port, allowing at most four legs."""
    stop = origin
    minutes = 0
    for _ in range(4):
        if stop == "port":
            return minutes
        dest = read("via/" + stop)
        if dest is None:
            dest = read("next/" + stop)
        if type(dest) is not str:  # A suspension takes priority over the normal route.
            return None
        travel = read("time/" + stop + "/" + dest)
        zone = read("zone/" + stop)
        if type(travel) is not int or travel < 0 or type(zone) is not str:
            return None
        delay = read("delay/" + zone)
        if delay is not None:
            if type(delay) is not int or delay < 0:
                return None
            minutes += delay
        minutes += travel
        stop = dest
    return minutes if stop == "port" else None


def _roads(rng):
    initial = {}
    stops = []
    for i in range(8):
        junction = f"j{i}"
        initial["next/" + junction] = f"trunk{i % 2}"
        initial["zone/" + junction] = junction
        for t in range(2):
            initial[f"time/{junction}/trunk{t}"] = rng.randint(6, 14)
        for k in range(6):
            stop = f"s{i}-{k}"
            stops.append(stop)
            initial["next/" + stop] = junction
            initial["zone/" + stop] = junction
            initial[f"time/{stop}/{junction}"] = rng.randint(2, 8)
    for src, dest in (("trunk0", "dock"), ("trunk1", "dock"), ("dock", "port")):
        initial["next/" + src] = dest
        initial["zone/" + src] = "center"
        initial[f"time/{src}/{dest}"] = rng.randint(3, 9)

    # The annex starts without a published link, then opens between refreshes.
    deltas = [{}, {"next/dock": "port", "via/dock": None},
              {"next/annex": "j0", "zone/annex": "j0", "time/annex/j0": 5}, {}]
    for i in rng.sample(range(8), 8):
        junction = f"j{i}"
        leaf = f"s{i}-{rng.randrange(6)}"
        local = f"time/{leaf}/{junction}"
        normal = f"time/{junction}/trunk{i % 2}"
        override = "via/" + junction
        # Revise the ordinary link while the diversion masks it.
        deltas.extend([
            {local: initial[local] + rng.randint(1, 4)},
            {override: f"trunk{1 - i % 2}"},
            {normal: initial[normal] + rng.randint(1, 3)},
            {override: b"suspended"},
            {override: None, "delay/" + junction: rng.randint(1, 4)},
            {"delay/center": rng.randint(0, 3)},
        ])
    frames = []
    for i, delta in enumerate(deltas):
        board = stops + ["annex", "port", stops[i % len(stops)]]
        frames.append((delta, [] if i == 2 else board))
    return initial, frames


def _connection(group, read):
    """Minutes to a departure in the next half hour, False if none fits."""
    ready = read("ready/" + group)
    if type(ready) is not int or not 0 <= ready < 180:
        return None
    line = read("line/" + group)
    size = read("size/" + group)
    if type(line) is not str or type(size) is not int or size < 1:
        return None
    first = ((ready + 9) // 10) * 10
    for departure in range(first, min(first + 30, 180), 10):
        free = read("seats/" + line + "/" + str(departure))
        if type(free) is int and free >= size:
            return departure - ready
    return False


def _timetable(rng):
    lines = [f"r{i}" for i in range(12)]
    groups = [f"g{i}" for i in range(96)]
    ready = {g: rng.randrange(180) for g in groups}
    initial = {}
    for line in lines:
        for minute in range(0, 180, 10):
            initial[f"seats/{line}/{minute}"] = rng.randrange(10)
    for i, group in enumerate(groups):
        initial["line/" + group] = lines[i % len(lines)]
        initial["size/" + group] = rng.randint(1, 7)
        initial["ready/" + group] = ready[group]

    # A connection on the minute, a disruption, a missing forecast and recovery.
    group = rng.choice(groups)
    ready[group] = rng.randrange(1, 15) * 10
    forecast = "ready/" + group
    initial[forecast] = ready[group]
    prefix = "seats/" + initial["line/" + group] + "/"
    a, b, c = (prefix + str(ready[group] + k) for k in (0, 10, 20))
    initial[a] = initial["size/" + group]
    edits = [{}, {a: None, b: 0, c: b"hold"}, {forecast: None},
             {key: initial[key] for key in (a, b, c, forecast)}]
    frames = [(delta, groups.copy()) for delta in edits]

    # Isolated feeder revisions surround a period of network-wide retiming.
    for changed, rounds in ((3, 8), (88, 18), (6, 10)):
        for _ in range(rounds):
            delta = {}
            for g in rng.sample(groups, changed):
                ready[g] = min(179, max(0, ready[g] + rng.randint(-6, 6)))
                delta["ready/" + g] = ready[g]
            line = rng.choice(lines)
            depart = 10 * rng.randrange(18)
            delta[f"seats/{line}/{depart}"] = rng.choice((0, 2, 5, 9, None))
            frames.append((delta, groups.copy()))
    return initial, frames


def cases(seed):
    """Yield a route board and a transfer schedule with independent generators."""
    rng = Random(seed)
    yield ("h-diversions", _ride, *_roads(Random(rng.getrandbits(64))))
    yield ("h-connections", _connection, *_timetable(Random(rng.getrandbits(64))))
