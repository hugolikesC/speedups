"""Passenger bulletins for a grid of morning bus services."""

import json
from functools import partial
from random import Random


_EAST = ("Quarry", "Briar", "Arcade", "Foundry", "Exchange", "College", "Mill", "Depot")
_NORTH = ("Bay", "Café", "Pines", "Grove", "Arts", 'Gate "B"', "Hill", "Docks", "Canal")
_CLOSED = "Stop closed"
_NOTICES = (_CLOSED, "Board across the square", "Use bay 2", "Step-free entrance closed")


def _routes():
    """Number crossings row by row, then give each route two terminals."""
    height, width = len(_EAST), len(_NORTH)
    start = height * width
    for row in range(height):
        yield f"E{row + 1}", (start, *range(row * width, (row + 1) * width), start + 1)
        start += 2
    for col in range(width):
        crossings = range((height - 1) * width + col, -1, -width)
        yield f"N{col + 1}", (start, *crossings, start + 1)
        start += 2


def _forecasts(seed, stop_count, routes):
    rng = Random(seed)
    storm_days = rng.sample(range(14), 4)
    snapshots = []
    for day in range(14):
        # Eight forecasts for the same upcoming trips, then a fresh morning.
        state = [None] * stop_count
        origins = []
        for _, path in routes:
            origins.append(len(state))
            state.append(rng.choice((-1, 0, 0, 0, 1, 2, 3)))
            state.extend(rng.choice((-2, -1, -1, 0, 0, 0, 1, 1, 2)) for _ in path[1:])
        snapshots.append(tuple(state))

        first, second = rng.sample(range(stop_count), 2)
        state[first] = rng.choice(_NOTICES)
        snapshots.append(tuple(state))
        correction = rng.randrange(stop_count, len(state))
        state[correction] += rng.randint(1, 4)
        snapshots.append(tuple(state))

        # Severe weather delays all departures and cuts one trip short.
        ordinary = state[stop_count:]
        line = rng.randrange(len(routes))
        section = origins[line] + rng.randrange(1, len(routes[line][1]) - 1)
        if day in storm_days:
            for origin in origins:
                state[origin] += rng.randint(5, 10)
            state[section] = None
        elif rng.randrange(5) == 0:
            state[section] = None
        else:
            state[section] += rng.randint(2, 5)
        snapshots.append(tuple(state))

        if day % 3:  # Some polls carry no new information.
            state[second] = rng.choice(_NOTICES)
        snapshots.append(tuple(state))
        state[first] = None
        snapshots.append(tuple(state))
        state[stop_count:] = ordinary
        snapshots.append(tuple(state))
        state[second] = None
        state[correction] -= 1
        snapshots.append(tuple(state))

    frames = [{}]
    for old, new in zip(snapshots, snapshots[1:]):
        frames.append({i: value for i, value in enumerate(new) if value != old[i]})
    return snapshots[0], frames


def _delay(change, previous=0):
    if change is None or previous is None:
        return None
    return max(0, previous + change)


def _service(code, minutes):
    if minutes is None:
        return code + " no service"
    return f"{code} +{minutes} min" if minutes else code + " on time"


def _message(note, *services):
    if note == _CLOSED:
        return note
    text = " / ".join(services)
    return text if note is None else text + " · " + note


def case(seed: int):
    names = tuple(f"{row} × {col}" for row in _EAST for col in _NORTH)
    names += tuple(f"{row} · {end}" for row in _EAST for end in ("West", "East"))
    names += tuple(f"{col} · {end}" for col in _NORTH for end in ("South", "North"))
    routes = tuple(_routes())
    initial, frames = _forecasts(seed, len(names), routes)
    nodes = []

    def emit(fn, *parents):
        nodes.append((fn, parents))
        return len(initial) + len(nodes) - 1

    feeds = [[] for _ in names]
    slot = len(names)
    for code, path in routes:
        label = partial(_service, code)
        prev = None
        for stop in path:
            prev = emit(_delay, slot) if prev is None else emit(_delay, slot, prev)
            feeds[stop].append(emit(label, prev))
            slot += 1
    targets = tuple(emit(_message, i, *lines) for i, lines in enumerate(feeds))
    return initial, tuple(nodes), targets, names, frames


class _Board:
    """Rebuild from the current inputs by scanning each bus route once."""

    def __init__(self, initial, names):
        self.state = list(initial)
        self.routes = tuple(_routes())
        self.order = sorted((name, i) for i, name in enumerate(names))
        self.encode = json.JSONEncoder(
            ensure_ascii=True, separators=(",", ":"), allow_nan=False
        ).encode

    def apply(self, edits) -> bytes:
        state = self.state
        for index, value in edits.items():
            state[index] = value

        slot = len(self.order)
        messages = [""] * slot
        for code, path in self.routes:
            delay = 0
            for stop in path:
                change = state[slot]
                slot += 1
                if delay is None or change is None:
                    delay = None
                    text = code + " no service"
                else:
                    delay += change
                    if delay <= 0:
                        delay = 0
                        text = code + " on time"
                    else:
                        text = f"{code} +{delay} min"
                if messages[stop]:
                    text = messages[stop] + " / " + text
                messages[stop] = text

        rows = []
        for name, stop in self.order:
            text = messages[stop]
            note = state[stop]
            if note is not None:
                text = note if note == _CLOSED else text + " · " + note
            rows.append((name, text))
        return (self.encode(rows) + "\n").encode("ascii")


def direct(initial, names):
    return _Board(initial, names)
