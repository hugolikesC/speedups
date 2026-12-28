"""Rank car rental turnarounds for a dispatcher reviewing pickup delays."""

from operator import itemgetter
from random import Random


_FIELDS = ("clean", "wash", "hand", "pump", "plug", "drive")
_SLOTS = 288                 # Five-minute pickup slots in one day.
_PLANS = 12                  # Three energy options times four cleaning plans.
_MAX_BAND = 14
_LIMIT = 12


def label():
    return "Rental car turnaround dispatch"


def k():
    return _LIMIT


def score(item, read):
    """Projected minutes late if this car is dispatched next."""
    profile, slot = divmod(item, _SLOTS)
    depot, plan = divmod(profile, _PLANS)
    suffix = "_" + str(depot)
    ready = read("clean" + suffix) + (14 if plan & 1 else 6)
    if plan & 2:
        wash = read("wash" + suffix)
        if wash == -1:
            ready = max(ready, read("hand" + suffix)) + 12
        else:
            ready = max(ready, wash) + 5
    energy = plan // 4
    if energy == 1:
        ready = max(ready, read("pump" + suffix)) + 4
    elif energy == 2:
        ready = max(ready, read("plug" + suffix)) + 18
    return ready + read("drive" + suffix) - 5 * slot


def post(value):
    """Allow ten minutes of handoff margin, then round urgency up in five-minute bands."""
    return min(_MAX_BAND, max(0, (value + 14) // 5))


def _leaders(items, bands):
    # Gather one byte per position. Repeated requests occupy separate positions.
    line = bytes(itemgetter(*items)(bands))
    leaders = []
    for band in range(_MAX_BAND, -1, -1):
        pos = line.find(band)
        while pos >= 0:
            leaders.append(pos)
            if len(leaders) == _LIMIT:
                return tuple(leaders)
            pos = line.find(band, pos + 1)
    return tuple(leaders)


def special(payload):
    initial, frames = payload
    state = dict(initial)
    sites = len(state) // len(_FIELDS)
    names = [tuple(f"{f}_{i}" for f in _FIELDS) for i in range(sites)]
    dirty = [True] * sites

    # A profile's grades across the day are a slice of one descending staircase.
    ramp = bytes([_MAX_BAND]) * _SLOTS + bytes(range(_MAX_BAND - 1, 0, -1)) + bytes(_SLOTS)
    origin = len(ramp) - _SLOTS
    offsets = [-1] * (sites * _PLANS)
    bands = bytearray(len(offsets) * _SLOTS)
    answers = []
    previous = None
    for changes, items in frames:
        for field, value in changes:
            if state[field] != value:
                state[field] = value
                dirty[int(field.partition("_")[2])] = True

        revised = False
        for site, needed in enumerate(dirty):
            if not needed:
                continue
            dirty[site] = False
            clean, wash, hand, pump, plug, drive = map(state.__getitem__, names[site])
            wash, duration = (hand, 12) if wash == -1 else (wash, 5)
            quick, deep = clean + 6, clean + 14
            done = (quick, deep, max(quick, wash) + duration, max(deep, wash) + duration)
            for method, end in enumerate(done):
                times = (end, max(end, pump) + 4, max(end, plug) + 18)
                for energy, finish in enumerate(times):
                    p = _PLANS * site + 4 * energy + method
                    offset = max(0, origin - (finish + drive + 14) // 5)
                    if offsets[p] != offset:
                        offsets[p] = offset
                        start = p * _SLOTS
                        bands[start:start + _SLOTS] = ramp[offset:offset + _SLOTS]
                        revised = True
        if revised or items != previous:
            result = _leaders(items, bands)
        answers.append(result)
        previous = items
    return tuple(answers)


def _snapshot(draw, minute, sites, busy):
    fields = []
    for site in range(sites):
        clean = minute + draw(24 if busy else 15)
        wash = -1 if busy and draw(5) == 0 else minute + 5 + draw(28)
        hand = minute + 8 + draw(32)
        pump = minute + 4 + draw(25)
        plug = minute + 9 + draw(42)
        drive = 2 + draw(7)
        values = (clean, wash, hand, pump, plug, drive)
        fields.extend((f"{field}_{site}", v) for field, v in zip(_FIELDS, values))
    return tuple(fields)


def _ticket(site, plan, slot):
    return (site * _PLANS + plan) * _SLOTS + slot


def _ordinary(draw):
    sites = 6
    slot = 84 + draw(37)
    minute = 5 * slot
    initial = _snapshot(draw, minute, sites, False)
    hub = draw(sites)
    # Arrivals on two shuttle runs share pickup slots and service packages.
    regulars = tuple(_ticket(site, plan, slot + delay)
                     for site in (hub, (hub + 1) % sites)
                     for plan in (0, 2, 4, 6, 10) for delay in (6, 10))

    def arrival():
        if draw(10) < 6:
            return regulars[draw(len(regulars))]
        return _ticket(draw(sites), draw(_PLANS), slot + 3 + draw(19))

    queue = [arrival() for _ in range(168)]
    frames = [((), tuple(queue))]
    for step in range(1, 32):
        if step == 8:
            changes = ((f"wash_{hub}", -1),)
        elif step == 9:
            changes = ((f"hand_{hub}", minute + 34 + draw(12)),)
        elif step == 12:
            changes = ((f"wash_{hub}", minute + 10 + draw(14)),)
        elif step % 7 == 0:
            changes = ()
        else:
            site = draw(sites)
            field = ("clean", "hand", "pump", "plug")[draw(4)]
            changes = ((f"{field}_{site}", minute + 5 + draw(34)),)
        # Some refreshes update estimates while leaving the queue in place.
        if step % 5:
            leaving = 12 + draw(9)
            for _ in range(leaving):
                queue.pop(draw(len(queue)))
            queue.extend(arrival() for _ in range(leaving + draw(5) - 2))
        frames.append((changes, tuple(queue)))
    return initial, tuple(frames)


def _adverse(draw):
    # Successive arrival waves during a busy shift refresh the whole network.
    sites = 6
    start = 76 + draw(29)
    initial = _snapshot(draw, 5 * start, sites, True)
    frames = []
    for wave in range(28):
        slot = start + 2 * wave
        changes = _snapshot(draw, 5 * slot, sites, True) if wave else ()
        items = []
        for _ in range(164 + draw(49)):
            site = draw(sites)
            if draw(5) == 0:
                plan, delay = 2, 7
            else:
                plan, delay = draw(_PLANS), 3 + draw(23)
            items.append(_ticket(site, plan, slot + delay))
        frames.append((changes, tuple(items)))
    return initial, tuple(frames)


def cases(seed):
    random = Random(seed).random

    def draw(limit):
        return int(random() * limit)

    return {"ordinary": _ordinary(draw), "adverse": _adverse(draw)}
