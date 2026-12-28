"""A theatre's weekly rehearsal board under changing venue bookings."""

from random import Random


_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_SPACES = ("stage", "studio", "meeting")
# Preferred space and preparation time, alternate space and preparation time.
_RULES = ((0, 30, None, 0), (0, 10, 1, 20), (1, 5, 2, 10))
_LENGTHS = 12
_MINUTES = 15


def label():
    return "Theatre rehearsal time to reschedule"


def _window(day, room, read):
    prefix = day + "_" + _SPACES[room]
    status = read(prefix + "_status")
    if status == 0:
        return 0
    if status == 1:
        end = read(day + "_close")
    else:
        end = read(prefix + "_handover") - read(prefix + "_reset")
    return max(0, end - read(prefix + "_release"))


def score(item, read):
    """Return the requested minutes that cannot fit in a single space."""
    group, duration = divmod(item, _LENGTHS)
    weekday, kind = divmod(group, len(_RULES))
    day = _DAYS[weekday]
    requested = (duration + 1) * _MINUTES
    first, prep, backup, extra = _RULES[kind]
    available = max(0, _window(day, first, read) - prep)
    if available >= requested:
        return 0
    if backup is not None:
        available = max(available, _window(day, backup, read) - extra)
    return max(0, requested - available)


def post(value):
    """Charge a whole quarter-hour for any partial block that must move."""
    return (value + _MINUTES - 1) // _MINUTES


def special(payload):
    """Update the response table of the affected days before each preview."""
    initial, frames = payload
    state = dict(initial)
    read = state.__getitem__
    offsets = {day: d * len(_RULES) for d, day in enumerate(_DAYS)}
    dirty = dict.fromkeys(_DAYS)
    fitted = [-1] * (len(_DAYS) * len(_RULES))
    table = bytearray(256)
    # Slice k of this ramp gives the twelve replies when k blocks fit.
    ramp = bytes(_LENGTHS) + bytes(range(1, _LENGTHS + 1))
    profiles = tuple(ramp[_LENGTHS - k:2 * _LENGTHS - k]
                     for k in range(_LENGTHS + 1))
    previous = None
    codes = b""
    reply = ()
    out = []
    for changes, items in frames:
        for field, value in changes:
            if state[field] != value:
                state[field] = value
                dirty[field[:3]] = None

        changed = False
        for day in dirty:
            windows = tuple(_window(day, room, read) for room in range(len(_SPACES)))
            for group, (first, prep, backup, extra) in enumerate(_RULES, offsets[day]):
                minutes = max(0, windows[first] - prep)
                if backup is not None:
                    minutes = max(minutes, windows[backup] - extra)
                blocks = min(_LENGTHS, minutes // _MINUTES)
                if fitted[group] != blocks:
                    fitted[group] = blocks
                    start = group * _LENGTHS
                    table[start:start + _LENGTHS] = profiles[blocks]
                    changed = True
        dirty.clear()
        if items != previous:
            codes = bytes(items)
            previous = items
            changed = True
        if changed:
            reply = tuple(codes.translate(table))
        out.append(reply)
    return tuple(out)


def _schedule(day, draw, reserved_for_draft=None):
    fields = [(day + "_close", 1200 + 15 * draw(9))]
    for i, space in enumerate(_SPACES):
        prefix = day + "_" + space
        status = 1 if i == reserved_for_draft else (0, 1, 1, 2, 2)[draw(5)]
        release = 960 + 15 * draw(11)
        fields.extend(((prefix + "_status", status),
                       (prefix + "_release", release),
                       (prefix + "_handover", release + 120 + 15 * draw(7)),
                       (prefix + "_reset", 10 + 5 * draw(5))))
    return tuple(fields)


def _proposal(draw):
    # Separate rehearsal calls can request the same type and duration.
    kind = draw(len(_RULES))
    blocks = (1, 2, 3, 4, 4, 6, 6, 8, 8, 10, 12)[draw(11)]
    return kind * _LENGTHS + blocks - 1


def _board(calls):
    return tuple(d * len(_RULES) * _LENGTHS + call
                 for call in calls for d in range(len(_DAYS)))


def _weekly_review(draw):
    plans = tuple(draw(len(_SPACES)) for _ in _DAYS)
    initial = tuple(pair for day, room in zip(_DAYS, plans)
                    for pair in _schedule(day, draw, room))
    calendar = dict(initial)
    calls = [_proposal(draw) for _ in range(20)]
    frames = [((), _board(calls))]
    for d, day in enumerate(_DAYS):
        room = plans[d]
        prefix = day + "_" + _SPACES[room]
        # Draft a hire while the space is still open, confirm it, then
        # revise the handover. Only confirmed hires affect the rehearsal.
        handover = calendar[prefix + "_release"] + 45 + 15 * draw(5)
        draft = ((prefix + "_handover", handover), (prefix + "_reset", 10 + 5 * draw(5)))
        frames.append((draft, _board(calls)))
        frames.append((((prefix + "_status", 2),), _board(calls)))
        adjustment = (-10, -5, 5, 10, 15, 30)[draw(6)]
        frames.append((((prefix + "_handover", handover + adjustment),), _board(calls)))

        other = day + "_" + _SPACES[(room + 1 + draw(2)) % len(_SPACES)]
        status = other + "_status"
        frames.append((((status, 0 if calendar[status] else 1),), _board(calls)))
        if d % 2:
            calls.pop(draw(len(calls)))
        else:
            calls.insert(draw(len(calls) + 1), _proposal(draw))
        frames.append(((), _board(calls)))
    return initial, tuple(frames)


def _tour_options(draw):
    # Compare proposed residencies. Each option replaces most of the week
    # and comes with a different list of calls.
    initial = tuple(pair for day in _DAYS for pair in _schedule(day, draw))
    frames = []
    for i in range(32):
        changes = ()
        if i:
            length = 4 + draw(4)
            first = draw(len(_DAYS) - length + 1)
            changes = tuple(pair for day in _DAYS[first:first + length]
                            for pair in _schedule(day, draw))
        calls = [_proposal(draw) for _ in range(18 + draw(11))]
        frames.append((changes, _board(calls)))
    return initial, tuple(frames)


def cases(seed):
    rng = Random(seed)

    def draw(stop):
        return int(rng.random() * stop)

    return {"ordinary": _weekly_review(draw), "adverse": _tour_options(draw)}
