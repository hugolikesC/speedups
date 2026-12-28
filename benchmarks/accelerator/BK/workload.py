"""Preview the shortest displayed waits among proposed attraction visits."""

from random import Random


_RIDES = 18
_ZONE_SIZE = 6
_SLOTS = 13  # now, then every five minutes through one hour
_CLOSED = 25  # one tier behind a displayed wait of 120 minutes


def label():
    return 'Park attraction wait forecasts'


def k():
    return 10


def score(item, read):
    """Seconds of work ahead at the proposed arrival, or -1 for closed."""
    ride, slot = divmod(item, _SLOTS)
    rate = read(f'rate_{ride}')
    if not rate:
        return -1
    work = read(f'line_{ride}') + rate * read(f'hold_{ride}')
    if slot:
        minutes = 5 * slot
        slope = read(f'joins_{ride}') - rate
        zone = ride // _ZONE_SIZE
        wave = read(f'wave_{zone}')
        if 0 < wave <= minutes:
            work = max(0, work + slope * wave) + read(f'extra_{zone}')
            minutes -= wave
        work = max(0, work + slope * minutes)
    return (60 * work + rate - 1) // rate


def post(value):
    """Larger is better. Cap displayed waits, then put closures last."""
    if value < 0:
        return -125
    return -5 * min(24, (value + 299) // 300)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    def pick(values, count):
        bag = list(values)
        return [bag.pop(draw(len(bag))) for _ in range(count)]

    def entrances():
        # Each entrance offers two neighboring zones. A second path to one
        # attraction gives distinct route suggestions for some equal slots.
        layouts = []
        for area in range(3):
            paths = []
            for hop in range(2):
                base = (area + hop) % 3 * _ZONE_SIZE
                for ride in pick(range(base, base + _ZONE_SIZE), _ZONE_SIZE):
                    paths.append((ride, 2 * hop + draw(3)))
            ride, earliest = paths[_ZONE_SIZE + draw(_ZONE_SIZE)]
            paths.append((ride, earliest + 1))
            layouts.append(paths)
        return layouts

    def panel(paths, detour):
        if detour:
            paths = paths.copy()
            i = draw(len(paths))
            ride, first = paths[i]
            paths[i] = ride, first + 1 + draw(3)
        return tuple(ride * _SLOTS + slot for slot in range(_SLOTS)
                     for ride, first in paths if slot >= first)

    def proposals():
        # Independent groups each compare four attractions in three slots.
        items = []
        for _ in range(8 + draw(7)):
            first = draw(_SLOTS - 2)
            rides = pick(range(_RIDES), 4)
            items.extend(ride * _SLOTS + slot for slot in range(first, first + 3)
                         for ride in rides)
        return tuple(items)

    def stream(busy):
        state = {}
        rates = [8 + draw(17) for _ in range(_RIDES)]
        closed = draw(_RIDES)
        for ride, rate in enumerate(rates):
            state[f'rate_{ride}'] = 0 if ride == closed else rate
            state[f'line_{ride}'] = rate * (8 + draw(37)) + draw(rate)
            state[f'hold_{ride}'] = 1 + draw(10) if draw(5) == 0 else 0
            state[f'joins_{ride}'] = rate - 5 + draw(10)
        for zone in range(3):
            state[f'wave_{zone}'] = 10 + draw(46) if zone != 2 else 0
            state[f'extra_{zone}'] = 25 + draw(91)
        initial = tuple(state.items())
        layouts = None if busy else entrances()
        frames = []
        for cycle in range(12):
            exception = draw(3) if not busy and cycle % 2 else -1
            for area in range(3):
                changes = {}
                if busy:
                    count = 12 + draw(7)
                else:
                    count = draw(3)
                for ride in pick(range(_RIDES), count):
                    name = f'line_{ride}'
                    if busy:
                        changes[name] = rates[ride] * (5 + draw(60)) + draw(rates[ride])
                    else:
                        changes[name] = max(0, state[name] + draw(121) - 60)
                    if busy or draw(5) == 0:
                        changes[f'joins_{ride}'] = rates[ride] - 5 + draw(11)
                    if draw(8) == 0:
                        changes[f'hold_{ride}'] = draw(13)

                # New crowd estimates as show schedules change. A wave of
                # zero minutes means no release is expected this hour.
                if busy or (area == 0 and cycle in (3, 6, 9)):
                    zone = draw(3) if busy else cycle // 3 - 1
                    changes[f'wave_{zone}'] = draw(61)
                    changes[f'extra_{zone}'] = 10 + draw(141)
                if area == 1 and (cycle == 5 or (busy and cycle % 3 == 0)):
                    changes[f'rate_{closed}'] = rates[closed]
                    closed = (closed + 1 + draw(_RIDES - 1)) % _RIDES
                    changes[f'rate_{closed}'] = 0

                state.update(changes)
                items = proposals() if busy else panel(layouts[area], area == exception)
                frames.append((tuple(changes.items()), items))
        return initial, tuple(frames)

    return {'ordinary': stream(False), 'adverse': stream(True)}


def _fill(bands, ride, names, values):
    """Fill the thirteen displayed wait tiers for one affected ride."""
    rate, line, hold, joins, wave, extra = names
    service = values[rate]
    first = ride * _SLOTS
    if not service:
        bands[first:first + _SLOTS] = bytes((_CLOSED,)) * _SLOTS
        return

    base = values[line] + service * values[hold]
    slope = values[joins] - service
    release = values[wave]
    pivot = (release + 4) // 5 if release else _SLOTS
    # Lost service while the queue was empty cannot absorb a later crowd.
    jump = values[extra] + max(0, -(base + slope * release)) if release else 0
    divisor = 5 * service
    numerator = base + divisor - 1
    step = 5 * slope
    for slot in range(_SLOTS):
        if slot == pivot:
            numerator += jump
        tier = numerator // divisor
        bands[first + slot] = 0 if tier < 0 else 24 if tier > 24 else tier
        numerator += step


def _leaders(view, count):
    """Enumerate positions in wait order, keeping the original order on ties."""
    found = []
    find = view.find
    for tier in range(_CLOSED + 1):
        pos = find(tier)
        while pos >= 0:
            found.append(pos)
            if len(found) == count:
                return tuple(found), tier
            pos = find(tier, pos + 1)
    raise ValueError('too few proposals')


def special(payload):
    initial, frames = payload
    values = dict(initial)
    count = k()
    owners = {}
    fields = []
    for ride in range(_RIDES):
        zone = ride // _ZONE_SIZE
        names = (f'rate_{ride}', f'line_{ride}', f'hold_{ride}', f'joins_{ride}',
                 f'wave_{zone}', f'extra_{zone}')
        fields.append(names)
        for name in names:
            owners[name] = owners.get(name, 0) | (1 << ride)

    dirty = (1 << _RIDES) - 1
    bands = bytearray(256)
    answers = []
    memo = {}
    last_clip = None
    by_layout = {}
    masks = {}
    for changes, items in frames:
        for name, new in changes:
            if values[name] != new:
                values[name] = new
                dirty |= owners[name]
        while dirty:
            bit = dirty & -dirty
            ride = bit.bit_length() - 1
            _fill(bands, ride, fields[ride], values)
            dirty ^= bit

        layout = bytes(items)
        view = layout.translate(bands)
        # A previous cutoff is a hint only. A hit preserves at least k
        # positions, including all ties, ahead of every hidden position.
        clip = by_layout.get(layout, last_clip)
        signature = view.translate(clip) if clip is not None else None
        saved = memo.get(signature)
        if saved is None:
            answer, boundary = _leaders(view, count)
            exact = masks.get(boundary)
            if exact is None:
                exact = bytes(range(boundary + 1)).ljust(256, b'\xff')
                masks[boundary] = exact
            if clip != exact:
                signature = view.translate(exact)
            memo[signature] = answer, exact
        else:
            answer, exact = saved
        by_layout[layout] = last_clip = exact
        answers.append(answer)
    return tuple(answers)
