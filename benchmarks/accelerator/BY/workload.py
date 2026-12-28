"""Forecast displayed attraction waits for changing park information panels."""

from operator import itemgetter
from random import Random


_AREAS = 6
_PER_AREA = 4
_RIDES = _AREAS * _PER_AREA
_HORIZONS = 8


def label():
    return 'Park attraction wait forecasts'


def score(item, read):
    """Wait in whole seconds at the requested arrival time, or -1 if closed."""
    ride, lead = divmod(item, _HORIZONS)
    capacity = read(f'capacity_{ride}')
    if not capacity:
        return -1
    queue = read(f'queue_{ride}')
    if lead:
        arrivals = read(f'arrivals_{ride}')
        if arrivals:
            load = read(f'load_{ride // _PER_AREA}')
            arrivals = (arrivals * load + 50) // 100
        queue += lead * (arrivals - capacity)
    if queue <= 0:
        return 0
    return (300 * queue + capacity - 1) // capacity


def post(value):
    """Round up to five-minute bands on a display that stops at 120 minutes."""
    if value < 0:
        return -1
    return min(120, 5 * ((value + 299) // 300))


def _initial(pick):
    fields = []
    for area in range(_AREAS):
        fields.append((f'load_{area}', 85 + pick(31)))
    for ride in range(_RIDES):
        capacity = 30 + pick(91)
        queue = pick(14 * capacity + 1) if pick(8) else 0
        arrivals = capacity * (65 + pick(66)) // 100
        fields.extend(((f'capacity_{ride}', capacity), (f'queue_{ride}', queue),
                       (f'arrivals_{ride}', arrivals)))
    return tuple(fields)


def _panels(pick):
    initial = _initial(pick)
    state = dict(initial)

    def panel():
        first = _PER_AREA * pick(_AREAS)
        walk = pick(_HORIZONS - 1)
        return tuple(ride * _HORIZONS + walk + pick(2)
                     for ride in range(first, first + _PER_AREA))

    entrance = tuple(ride * _HORIZONS for ride in range(_RIDES))
    panels = [panel() for _ in range(32)]
    paused = pick(_RIDES)
    service = f'capacity_{paused}'
    normal = state[service]
    frames = []
    for tick in range(32):
        changes = {}
        if tick and tick % 8:
            first = pick(_RIDES)
            for j in range(1 + pick(3)):
                name = f'queue_{(first + j) % _RIDES}'
                changes[name] = max(0, state[name] + pick(25) - 12)
            if tick % 3 == 0:
                name = f'arrivals_{first}'
                changes[name] = max(0, state[name] + pick(11) - 5)
            if tick % 6 == 0:
                changes[f'load_{first // _PER_AREA}'] = 80 + pick(56)

        # A service pause hides incoming corrections until the ride reopens.
        if tick == 10:
            changes[service] = 0
        elif tick == 12:
            changes[f'queue_{paused}'] = pick(3 * normal)
            changes[f'arrivals_{paused}'] = normal // 2
        elif tick == 15:
            changes[service] = normal

        if tick in (4, 13, 23):
            panels.insert(pick(len(panels) + 1), panel())
        elif tick in (9, 20):
            panels.pop(pick(len(panels)))
        elif tick in (8, 17, 28):
            panels.append(panels.pop(0))
        elif tick and tick % 5 == 0:
            panels[pick(len(panels))] = panel()
        state.update(changes)
        items = entrance + tuple(item for group in panels for item in group)
        frames.append((tuple(changes.items()), items))
    return initial, tuple(frames)


def _crowd_shift(pick):
    initial = _initial(pick)
    nominal = dict(initial)
    state = dict(initial)
    focus = pick(_AREAS)
    frames = []
    for tick in range(32):
        changes = []
        if tick:
            # Reforecast the entire park as crowds move between areas.
            for area in range(_AREAS):
                changes.append((f'load_{area}', 65 + pick(96)))
            for ride in range(_RIDES):
                service = f'capacity_{ride}'
                capacity = nominal[service]
                name = f'queue_{ride}'
                intake = capacity * (50 + pick(106)) // 100
                changes.append((name, max(0, state[name] + pick(2 * capacity + 1) - capacity)))
                changes.append((f'arrivals_{ride}', intake))
                if tick % 4 == 0:
                    lanes = pick(10)
                    rate = 0 if lanes == 0 else capacity // 2 if lanes < 4 else capacity
                    changes.append((service, rate))
        state.update(changes)
        if tick and tick % 4 == 0:
            focus = (focus + 1) % _AREAS
        first = focus * _PER_AREA
        items = tuple(((first + row) % _RIDES) * _HORIZONS + lead
                      for row in range(_RIDES) for lead in range(_HORIZONS))
        frames.append((tuple(changes), items))
    return initial, tuple(frames)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    return {'ordinary': _panels(pick), 'adverse': _crowd_shift(pick)}


def _forecast(queue, capacity, base, load):
    """Compute one ride's complete displayed row using fused rounding."""
    if not capacity:
        return (-1,) * _HORIZONS
    rise = (base * load + 50) // 100 - capacity
    x = queue + capacity - 1
    first = min(24, x // capacity)
    last = min(24, max(0, (x + (_HORIZONS - 1) * rise) // capacity))
    if first == last:
        return (5 * first,) * _HORIZONS

    row = [5 * first]
    ceiling = 24 * capacity
    for _ in range(_HORIZONS - 2):
        x += rise
        row.append(0 if x < 0 else 120 if x >= ceiling else 5 * (x // capacity))
    row.append(5 * last)
    return tuple(row)


def special(payload):
    initial, frames = payload
    state = dict(initial)
    # A field can affect one ride, or every ride in the same area.
    names = []
    owners = {}
    for ride in range(_RIDES):
        fields = (f'queue_{ride}', f'capacity_{ride}', f'arrivals_{ride}',
                  f'load_{ride // _PER_AREA}')
        names.append(fields)
        for field in fields:
            owners[field] = owners.get(field, 0) | (1 << ride)

    rows = [None] * _RIDES
    board = [0] * (_RIDES * _HORIZONS)
    dirty = (1 << _RIDES) - 1
    previous_items = None
    answer = ()
    history = []
    for changes, items in frames:
        for field, value in changes:
            if state[field] != value:
                state[field] = value
                dirty |= owners[field]
        changed = False
        while dirty:
            ride = dirty.bit_length() - 1
            dirty ^= 1 << ride
            q, c, a, load = names[ride]
            row = _forecast(state[q], state[c], state[a], state[load])
            if rows[ride] != row:
                rows[ride] = row
                offset = ride * _HORIZONS
                board[offset:offset + _HORIZONS] = row
                changed = True
        if items != previous_items:
            # At least eight cards, so this gathers a tuple even with repeats.
            gather = itemgetter(*items)
            previous_items = items
            changed = True
        if changed:
            answer = gather(board)
        history.append(answer)
    return tuple(history)
