"""Independent turnaround quotes for a rental-car dispatch board."""

from operator import itemgetter
from random import Random


_DEPOTS = ("dock_", "gate_", "park_", "hill_", "east_", "west_", "lake_", "town_")
_POOLS = (
    ("express1", "express2", "express3"),
    ("wash1", "wash2", "wash3"),
    ("detail1", "detail2"),
    ("partner1", "partner2"),
)
# Eligible pools in increasing order of service minutes for each package.
_ROUTES = (
    ((0, 12), (1, 20), (3, 34)),
    ((1, 26), (2, 37), (3, 45)),
    ((2, 52), (3, 75)),
)
_TICKS = 288


def label():
    return "Rental car turnaround quotes"


def score(item, read):
    group, tick = divmod(item, _TICKS)
    depot, package = divmod(group, len(_ROUTES))
    prefix = _DEPOTS[depot]
    arrival = 5 * tick
    best = None
    for pool, duration in _ROUTES[package]:
        earliest = arrival + duration
        if best is not None and earliest >= best:
            break
        for bay in _POOLS[pool]:
            free = read(prefix + bay)
            if free <= arrival:
                return earliest
            finish = free + duration
            if best is None or finish < best:
                best = finish
    return best


def post(value):
    """First quarter-hour handoff at or after completion, in minutes."""
    return 15 * ((value + 14) // 15)


def _pick(rng, n):
    return int(rng.random() * n)


def _board(rng, now):
    fields = []
    for depot in _DEPOTS:
        backlog = now + 5 * _pick(rng, 7)
        for pool, delay in zip(_POOLS, (10, 20, 25, 5)):
            for name in pool:
                fields.append((depot + name, backlog + delay + 5 * _pick(rng, 17)))
    return tuple(fields)


def _ticket(rng, now):
    depot = _pick(rng, len(_DEPOTS))
    package = (0, 0, 1, 1, 1, 2)[_pick(rng, 6)]
    return (3 * depot + package) * _TICKS + now // 5 + _pick(rng, 25)


def _ordinary(rng):
    now = 540
    initial = _board(rng, now)
    board = list(initial)
    tickets = [_ticket(rng, now) for _ in range(176)]
    frames = []
    for frame in range(36):
        changes = []
        if frame % 6:
            available = list(range(len(board)))
            for _ in range(1 + _pick(rng, 3)):
                i = available.pop(_pick(rng, len(available)))
                name, old = board[i]
                delta = (-12, -8, -3, -2, 1, 3, 5, 8, 15)[_pick(rng, 9)]
                board[i] = (name, max(now, old + delta))
                changes.append(board[i])
        if frame:
            for _ in range(_pick(rng, 5)):
                tickets[_pick(rng, len(tickets))] = _ticket(rng, now)
        frames.append((tuple(changes), tuple(tickets)))
    return initial, tuple(frames)


def _adverse(rng):
    initial = _board(rng, 480)
    frames = []
    for frame in range(28):
        now = 480 + 15 * frame
        changes = _board(rng, now) if frame else ()
        tickets = tuple(_ticket(rng, now) for _ in range(128 + _pick(rng, 65)))
        frames.append((changes, tickets))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}


def _schedule(profile, ramp):
    """Build one day of quotes from successive plateaus and rising sections."""
    quotes = []
    for j in range(len(profile) - 1, -1, -1):
        duration, floor = profile[j]
        stop = min(_TICKS, (floor - duration) // 5 + 1)
        quotes.extend([floor] * (stop - len(quotes)))
        if stop == _TICKS:
            break
        end = _TICKS if not j else min(_TICKS, (profile[j-1][1] - duration) // 5 + 1)
        shift = (duration + 14) // 5
        quotes.extend(ramp[stop + shift:end + shift])
        if end == _TICKS:
            break
    return quotes


def special(payload):
    initial, frames = payload
    values = dict(initial)
    location, bays = {}, []
    for prefix in _DEPOTS:
        for pool in _POOLS:
            times = []
            for bay in pool:
                name = prefix + bay
                location[name] = len(bays), len(times)
                times.append(values[name])
            bays.append(times)

    longest = max(d for routes in _ROUTES for _, d in routes)
    ramp = [15 * (i // 3) for i in range(_TICKS + (longest + 14) // 5)]
    minima = [-1] * len(bays)
    dirty = dict.fromkeys(range(len(bays)))
    profiles = [None] * (len(_DEPOTS) * len(_ROUTES))
    quotes = [0] * (_TICKS * len(profiles))
    answers = []
    for changes, items in frames:
        for field, replacement in changes:
            g, i = location[field]
            old = bays[g][i]
            bays[g][i] = replacement
            if old == minima[g] or replacement < minima[g]:
                dirty[g] = None

        affected = {}
        for g in dirty:
            free = min(bays[g])
            if free != minima[g]:
                minima[g] = free
                affected[g // len(_POOLS)] = None
        dirty.clear()

        for depot in affected:
            base = depot * len(_POOLS)
            for package, routes in enumerate(_ROUTES):
                profile = []
                for pool, duration in routes:
                    floor = post(minima[base + pool] + duration)
                    if not profile or floor < profile[-1][1]:
                        profile.append((duration, floor))
                group = depot * len(_ROUTES) + package
                if profile != profiles[group]:
                    profiles[group] = profile
                    offset = _TICKS * group
                    quotes[offset:offset + _TICKS] = _schedule(profile, ramp)
        answers.append(itemgetter(*items)(quotes))
    return tuple(answers)
