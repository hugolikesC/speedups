"""Changing travel costs on two synthetic, forward-only transport networks."""

from functools import partial
from random import Random
from typing import NamedTuple


def _draw(seed, stream):
    """Use only the stable seeded random() sequence for discrete draws."""
    roll = Random(f"{stream}/{seed}").random
    return lambda choices: choices[int(roll() * len(choices))]


def _add(nodes, inputs, fn, *parents):
    index = len(inputs) + len(nodes)
    nodes.append((fn, parents))
    return index


def _best(*options):
    result = None
    for value in options:
        if value is not None and (result is None or value < result):
            result = value
    return result


# A morning journey planner. Stop zero is the origin. Stops 1 to 42
# form six successive districts of seven stops each.
_STARTS = (420, 450, 480)


class Service(NamedTuple):
    source: int
    stop: int
    headway: int
    phase: int
    transfer: int
    ride: int


def services(seed):
    pick = _draw(seed, "services")
    links = []
    for district in range(6):
        for lane in range(7):
            stop = 1 + 7 * district + lane
            if district == 0:
                sources = [0]
            else:
                sources = [stop - 7 + step for step in (-1, 0, 1) if 0 <= lane + step < 7]
                if district in (2, 4) and lane in (1, 3, 5):
                    sources.append(stop - 14)
            for source in sources:
                gap = pick((5, 6, 8, 10, 12, 15))
                phase = pick(range(gap))
                transfer = pick(range(1, 4)) if source else 0
                ride = pick(range(10, 17)) if stop - source == 14 else pick(range(5, 13))
                links.append(Service(source, stop, gap, phase, transfer, ride))
    return tuple(links)


def _arrive(gap, phase, transfer, arrival, ride):
    if arrival is None or ride is None:
        return None
    ready = arrival + transfer
    return ready + (phase - ready) % gap + ride


def _service_edits(seed, links):
    pick = _draw(seed, "forecasts")
    times = [s.ride for s in links]
    frames = [{}]
    base = len(_STARTS)

    def update(available):
        i = pick(available)
        times[i] = links[i].ride + pick((0, 0, 0, 1, 2, 4, 7, 9))
        frames.append({base + i: times[i]})

    # First an interchange, then two terminals temporarily stop accepting
    # arrivals. Other running-time forecasts continue to come in.
    first = pick(range(36, 43))
    second = pick([v for v in range(36, 43) if v != first])
    for stop in (pick(range(15, 22)), first, second):
        for _ in range(18):
            update(range(len(links)))
        restore = {base + i: times[i] for i, s in enumerate(links) if s.stop == stop}
        frames.append({key: None for key in restore})
        active = [i for i, s in enumerate(links) if s.stop != stop]
        for _ in range(6):
            update(active)
        frames.append(restore)
        frames.append({})
    return frames


def _planner(seed):
    links = services(seed)
    inputs = _STARTS + tuple(s.ride for s in links)
    incoming = [[] for _ in range(43)]
    for i, s in enumerate(links, len(_STARTS)):
        ride = partial(_arrive, s.headway, s.phase, s.transfer)
        incoming[s.stop].append((ride, s.source, i))

    nodes, targets = [], []
    for start in range(len(_STARTS)):
        arrivals = [start]
        for connections in incoming[1:]:
            choices = [_add(nodes, inputs, fn, arrivals[u], i) for fn, u, i in connections]
            arrivals.append(choices[0] if len(choices) == 1 else _add(nodes, inputs, _best, *choices))
        targets.extend(arrivals[-7:])
    return inputs, tuple(nodes), tuple(targets), _service_edits(seed, links)


# A dispatch map. Junctions 0 to 71 are eight belts of nine junctions
# leading toward a common hub at 72. Bypasses skip one belt.
class Road(NamedTuple):
    source: int
    end: int
    metres: int
    limit: int
    signal: int
    tolled: bool


def roads(seed):
    pick = _draw(seed, "roads")
    links = []
    for source in range(72):
        belt, lane = divmod(source, 9)
        if belt == 7:
            ends = [72]
        else:
            ends = [source + 9 + step for step in (-1, 0, 1) if 0 <= lane + step < 9]
            if belt < 6 and lane in (1, 4, 7):
                ends.append(source + 18)
        for end in ends:
            if end == source + 18:
                road = Road(source, end, pick(range(2100, 4401)), 80, 0, True)
            else:
                road = Road(source, end, pick(range(700, 2351)),
                            pick((35, 45, 55)), pick(range(8, 36)), False)
            links.append(road)
    return tuple(links)


def _traffic(seed, links):
    pick = _draw(seed, "traffic")
    ramp = pick((1, 4, 7))

    def report(tick):
        # The morning peak moves inward. Roads in a belt share a local
        # disturbance as well as having their own reported speed variation.
        losses = [max(0, 24 - abs(tick - (24 + 2 * b))) for b in range(8)]
        local = [pick(range(6)) for _ in losses]
        speeds = []
        for road in links:
            if road.source == ramp and not road.tolled and 28 <= tick < 32:
                speeds.append(None)
                continue
            belt = road.source // 9
            loss = losses[belt] // 2 if road.tolled else losses[belt]
            speeds.append(max(8, road.limit - loss - local[belt] - pick(range(9))))
        return tuple(speeds)

    previous = initial = report(0)
    frames = [{}]
    for tick in range(1, 72):
        current = report(tick)
        frames.append({i: v for i, v in enumerate(current) if v != previous[i]})
        previous = current
    return initial, frames


def _seconds(metres, signal, speed):
    if speed is None:
        return None
    # Ceiling of 3.6 * metres / (km per hour), plus a fixed signal delay.
    units = 5 * speed
    return (18 * metres + units - 1) // units + signal


def _extend(cost, remaining):
    if cost is None or remaining is None:
        return None
    return cost + remaining


def _dispatch(seed):
    links = roads(seed)
    inputs, frames = _traffic(seed, links)
    nodes, targets = [], []
    outgoing = [[] for _ in range(72)]
    for i, road in enumerate(links):
        fn = partial(_seconds, road.metres, road.signal)
        outgoing[road.source].append((road, _add(nodes, inputs, fn, i)))

    # Both fleets share the same road travel times. Compute remaining
    # travel time in reverse order, with a separate route choice per fleet.
    for tolls_allowed in (True, False):
        best = {}
        for u in reversed(range(72)):
            choices = []
            for road, cost in outgoing[u]:
                if tolls_allowed or not road.tolled:
                    choices.append(cost if road.end == 72 else
                                   _add(nodes, inputs, _extend, cost, best[road.end]))
            best[u] = choices[0] if len(choices) == 1 else _add(nodes, inputs, _best, *choices)
        targets.extend(best[u] for u in range(9))
    return inputs, tuple(nodes), tuple(targets), frames


def cases(seed: int) -> dict[str, tuple]:
    """Return one sparse forecast stream and one broad traffic feed."""
    return {"m-transfer-forecasts": _planner(seed), "m-hub-traffic": _dispatch(seed)}
