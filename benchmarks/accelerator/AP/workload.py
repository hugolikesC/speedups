"""Shortlist alternative rehearsal bookings on a changing theatre calendar."""

from random import Random


_WINDOWS = tuple(f"open_{i}" for i in range(84))
_PREP = ("prep_main", "prep_loft", "prep_studio", "prep_hall")
_RUN = ("blocking", "scene", "cues", "dress")
_CREW = ("crew_mon", "crew_tue", "crew_wed", "crew_thu",
         "crew_fri", "crew_sat", "crew_sun")


def label():
    return "Theatre rehearsal booking shortlist"


def k():
    return 8


def score(item, read):
    # Four session types per window, four rooms per period, three
    # periods per day. The last two session types need a technical crew.
    window, session = divmod(item, 4)
    minutes = read(_WINDOWS[window])
    if minutes == 0:
        return -1
    if session >= 2 and not read(_CREW[window // 12]):
        return -1
    return minutes - read(_PREP[window % 4]) - read(_RUN[session])


def post(value):
    """Service band from remaining minutes after a rehearsal."""
    if value < 0:
        return 0
    if value >= 30:
        return 3
    return 1 + value // 15


def _calendar(draw, festival):
    def opening():
        if draw(10) < (4 if festival else 3):
            return 0
        return 70 + 5 * draw(11) if festival else 75 + 5 * draw(22)

    def changeover():
        return (10 if festival else 5) + 5 * draw(4)

    def duration(session):
        base = (75, 85, 100, 120) if festival else (55, 70, 85, 110)
        return base[session] + 5 * draw(3)

    def offer():
        day = draw(7)
        period = (0, 1, 1, 2, 2)[draw(5)]
        room = draw(4)
        return ((day * 3 + period) * 4 + room) * 4 + draw(4)

    settings = [(field, opening()) for field in _WINDOWS]
    settings.extend((field, changeover()) for field in _PREP)
    settings.extend((field, duration(i)) for i, field in enumerate(_RUN))
    settings.extend((field, int(draw(4) != 0)) for field in _CREW)
    initial = tuple(settings)
    queue = [] if festival else [offer() for _ in range(168)]
    frames = []
    for step in range(32):
        changes = {}
        if festival:
            # The desk opens a new company's list after receiving a
            # complete day's block allocations from the venue.
            queue = [offer() for _ in range(150 + draw(49))]
            if step:
                day = draw(7)
                for w in range(day * 12, day * 12 + 12):
                    changes[_WINDOWS[w]] = opening()
                changes[_CREW[day]] = draw(2)
                session = draw(4)
                changes[_RUN[session]] = duration(session)
        elif step and step % 8:
            # Active offers retain submission order. Old ones expire and
            # new ones join at the back while the calendar is revised.
            if step % 3 == 0:
                del queue[:1 + draw(3)]
            elif step % 5 == 0:
                queue.pop(draw(len(queue)))
            queue.extend(offer() for _ in range(draw(4)))
            for _ in range(1 + draw(2)):
                changes[_WINDOWS[draw(84)]] = opening()
            if step % 8 == 2:
                changes[_CREW[draw(7)]] = draw(2)
            elif step % 8 == 4:
                changes[_PREP[draw(4)]] = changeover()
            elif step % 8 == 6:
                session = draw(4)
                changes[_RUN[session]] = duration(session)
        frames.append((tuple(changes.items()), tuple(queue)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(limit):
        return int(rng.random() * limit)

    return {"ordinary": _calendar(draw, False), "adverse": _calendar(draw, True)}


def _invalidate(bands, field):
    # Invalidate every item that could read this field, including those
    # whose previous evaluation stopped before reaching it.
    if field.startswith("open_"):
        start = 4 * int(field[5:])
        bands[start:start+4] = (-1,) * 4
    elif field.startswith("prep_"):
        start = 4 * _PREP.index(field)
        for i in range(start, start + 4):
            bands[i::16] = (-1,) * 21
    elif field.startswith("crew_"):
        start = 48 * _CREW.index(field)
        bands[start+2:start+48:4] = (-1,) * 12
        bands[start+3:start+48:4] = (-1,) * 12
    else:
        bands[_RUN.index(field)::4] = (-1,) * 84


def special(payload):
    initial, frames = payload
    current = dict(initial)
    bands = [-1] * 336
    limit = k()
    answers = []
    for changes, items in frames:
        for field, new in changes:
            if current[field] != new:
                current[field] = new
                _invalidate(bands, field)
        buckets = ([], [], [], [])
        top = buckets[3]
        for pos, item in enumerate(items):
            band = bands[item]
            if band < 0:
                band = post(score(item, current.__getitem__))
                bands[item] = band
            if band == 3:
                top.append(pos)
                if len(top) == limit:
                    break
            elif len(buckets[band]) < limit:
                buckets[band].append(pos)
        if len(top) < limit:
            for band in (2, 1, 0):
                top.extend(buckets[band][:limit - len(top)])
                if len(top) == limit:
                    break
        answers.append(tuple(top))
    return tuple(answers)
