"""Select the next eight tote slots at a city library sorting depot."""

from random import Random


def label():
    return "City library shelving and reservation carts"


def k():
    return 8


def score(item, read):
    branch = item // 8
    mode = read(f"mode_{branch}")
    if mode == 0:
        return 0
    holds = read(f"holds_{item}")
    if holds:
        return 120 + 15 * holds + 30 * read(f"closing_{branch}")
    if mode == 1:
        return 0
    return min(120, 3 * read(f"queue_{item}"))


def post(value):
    return min(8, (value + 29) // 30)


def _inventory(rng):
    state = {}
    for branch in range(7):
        state[f"mode_{branch}"] = 2
        state[f"closing_{branch}"] = 0
        for collection in range(8):
            code = 8 * branch + collection
            state[f"holds_{code}"] = rng.randint(1, 6) if rng.randrange(4) == 0 else 0
            state[f"queue_{code}"] = rng.randrange(64)
    return state


def _ordinary(rng):
    state = _inventory(rng)
    initial = tuple(state.items())
    route = rng.sample(range(7), 7)
    rows = rng.sample(range(8), 8)
    rack = [8 * b + c for c in rows for b in route]
    frames = []
    for tick in range(36):
        changes = {}
        turn, phase = divmod(tick, 6)
        if phase == 0:
            # One branch takes final reservations while the previous cart departs.
            last = route[turn - 1]
            current = route[turn]
            changes[f"mode_{route[turn - 2]}"] = 2
            changes[f"mode_{last}"] = 0
            changes[f"closing_{last}"] = 0
            changes[f"mode_{current}"] = 1
            changes[f"closing_{current}"] = 1
            slots = rack * 3
            rack = rack[7:] + rack[:7]
            for _ in range(rng.randrange(3)):
                slots[rng.randrange(len(slots))] = rng.randrange(56)
        elif phase != 1:
            # A scan refresh can also report a missing or extra tote.
            if phase == 3:
                pos = rng.randrange(len(slots))
                if rng.randrange(2):
                    slots.pop(pos)
                else:
                    slots.insert(pos, rng.randrange(56))
            for _ in range(rng.randint(1, 4)):
                code = rng.randrange(56)
                if rng.randrange(4):
                    field = f"queue_{code}"
                    old = changes.get(field, state[field])
                    changes[field] = max(0, old + rng.randint(-4, 4))
                else:
                    field = f"holds_{code}"
                    old = changes.get(field, state[field])
                    changes[field] = old - 1 if old else 1
        state.update(changes)
        frames.append((tuple(changes.items()), tuple(slots)))
    return initial, tuple(frames)


def _adverse(rng):
    # A return surge triggers inventory reconciliations and hand-loaded racks.
    initial = tuple(_inventory(rng).items())
    frames = []
    for _ in range(36):
        changes = {}
        for branch in rng.sample(range(7), rng.randint(2, 4)):
            changes[f"mode_{branch}"] = rng.choice((0, 1, 2, 2, 2))
            changes[f"closing_{branch}"] = rng.randrange(2)
            for collection in range(8):
                code = 8 * branch + collection
                changes[f"holds_{code}"] = rng.randint(1, 6) if rng.randrange(2) else 0
                changes[f"queue_{code}"] = rng.randrange(96)
        slots = []
        for _ in range(rng.randint(2, 4)):
            slots.extend(rng.sample(range(56), rng.randint(45, 54)))
        frames.append((tuple(changes.items()), tuple(slots)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)
    return {"ordinary": _ordinary(rng), "adverse": _adverse(rng)}


def _select(packed, limit):
    positions = []
    for band in range(8, -1, -1):
        start = 0
        while (position := packed.find(band, start)) >= 0:
            positions.append(position)
            if len(positions) == limit:
                return tuple(positions), band
            start = position + 1
    raise ValueError("too few slots")


def special(payload):
    initial, frames = payload
    state = dict(initial)
    # Each branch has two switches and eight pairs of counters.
    codes = range((len(initial) // 18) * 8)
    names = []
    affected = {}
    for code in codes:
        fields = (f"mode_{code // 8}", f"holds_{code}",
                  f"closing_{code // 8}", f"queue_{code}")
        names.append(fields)
        for field in fields:
            affected.setdefault(field, []).append(code)

    bands = bytearray(256)
    limit = k()
    previous = None
    cutoff = 0
    answers = []
    for changes, items in frames:
        if previous is None or len(changes) >= len(codes) // 2:
            # Dense batches can bypass duplicate elimination and reverse lookups.
            state.update(changes)
            dirty = codes
        else:
            dirty = set()
            for field, value in changes:
                if state[field] != value:
                    state[field] = value
                    dirty.update(affected[field])

        relevant = False
        for code in dirty:
            mode_key, holds_key, closing_key, queue_key = names[code]
            mode = state[mode_key]
            if mode == 0:
                band = 0
            elif (holds := state[holds_key]):
                band = min(8, 4 + (holds + 1) // 2 + state[closing_key])
            elif mode == 1:
                band = 0
            else:
                band = min(4, (state[queue_key] + 9) // 10)
            old = bands[code]
            if band != old:
                if old >= cutoff or band >= cutoff:
                    relevant = True
                bands[code] = band

        if not relevant and items == previous:
            # All positions at or above the previous cutoff retain their bands.
            answers.append(answers[-1])
            continue
        winners, cutoff = _select(bytes(items).translate(bands), limit)
        answers.append(winners)
        previous = items
    return tuple(answers)
